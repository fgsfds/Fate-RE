"""Verify the complete fread implementation with modeled allocation, descriptor reads and refill."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack, unpack
from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_GRP_CALL, CS_GRP_JUMP
from capstone.x86 import X86_OP_IMM
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EIP, UC_X86_REG_EFLAGS, UC_X86_REG_DS, UC_X86_REG_ES,
    UC_X86_REG_SS, UC_X86_REG_GDTR,
)
from verify_c_leaf import parsed_leaf_object
from check_fread_header import BASE, RAW, SIZE, bind_fread
from check_runtime_copy_interiors import (
    COUNTS, add_prefix_fixup, exercise as exercise_copy, mutate_code, mutate_external,
)

STACK, STREAM, DEST, BUFFER, STOP = 0x3ff000, 0x380000, 0x320010, 0x330010, 0x2000
ERRNO, ALLOCATE, READ, FILL = 0x6468e, 0x64932, 0x649a9, 0x64a80
SAVED = (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
POISON = (0xaabb1122, 0xaabb2233, 0xaabb3344)


def check_object(image, obj, body):
    """Exercise the inlined copy and reject edits to the unsliced compiler object."""
    dis = Cs(CS_ARCH_X86, CS_MODE_32)
    dis.detail = True
    insns = list(dis.disasm(body, BASE))
    start, end = BASE + 0x79, BASE + 0x8f
    boundaries = {ins.address for ins in insns}
    assert sum(ins.size for ins in insns) == SIZE and {start, end} <= boundaries
    # Include both edges of the frame, the copy and the text EOF comparison.
    sites = {0, 0x58, 0x79, 0x8e, 0x19f, 0x1a1, SIZE - 1}
    for ins in insns:
        if ins.group(CS_GRP_JUMP) or ins.group(CS_GRP_CALL):
            assert ins.operands[0].type == X86_OP_IMM
            target = ins.operands[0].imm
            assert not start < target < end
            if ins.group(CS_GRP_JUMP):
                assert target in boundaries
            sites.add(ins.address - BASE + ins.imm_offset)
    raw = parsed_leaf_object(obj)[0][1]['data']
    for offset in sorted(sites):
        # The object still contains unlinked call displacements.
        corrupt = mutate_code(obj, offset, raw[offset] ^ 1)
        try:
            bind_fread(image, corrupt)
        except ValueError as error:
            assert str(error) == 'Changed fread code', str(error)
        else:
            raise AssertionError(f'Accepted an edit at fread+{offset:#x}')
    for corrupt, expected in (
            (mutate_external(obj, b'fill_buffer_', b'kill_buffer_'), 'Changed fread call sites'),
            (add_prefix_fixup(obj), 'Unexpected fread fixup kind')):
        try:
            bind_fread(image, corrupt)
        except ValueError as error:
            assert str(error) == expected, str(error)
        else:
            raise AssertionError('Accepted a changed fread dependency')
    cases = list(product(COUNTS, range(4), range(4)))
    for code in (image[RAW:RAW+SIZE], body):
        for case in cases:
            exercise_copy(code[0x79:0x8f], start, *case)
    return len(cases), len(sites) + 2


class Reader:
    def __init__(self, payload, buffered, capacity, line, fault):
        self.payload, self.cursor = payload, buffered
        self.capacity, self.line, self.fault = capacity, line, fault
        self.calls, self.events = 0, []

    def read(self, kind, count):
        self.events.append((kind,count))
        if self.fault >= 0 and self.calls == self.fault:
            self.calls += 1
            return None
        self.calls += 1
        # Short reads are allowed even when the request and file are larger.
        limit = 13 if self.fault == -2 else count
        data = self.payload[self.cursor:self.cursor+min(count,limit)]
        self.cursor += len(data)
        return data


def oracle(payload, buffered, capacity, line, fault, binary, size, count, has_buffer):
    reader = Reader(payload, buffered if has_buffer else 0, capacity, line, fault)
    flags = 1 | (0x40 if binary else 0) | (0x400 if line else 0)
    cursor, available, written = 0, buffered if has_buffer else 0, bytearray()
    if not has_buffer: flags |= 8
    requested = size*count
    events = [] if has_buffer else [('allocate',)]
    def refill():
        nonlocal cursor, available, flags
        data = reader.read('fill',1 if line else capacity)
        cursor = 0
        available = 0 if data is None else len(data)
        if data is None: flags |= 0x20
        elif not data: flags |= 0x10
        return data
    buffer = payload[:buffered]
    if binary:
        while len(written) < requested:
            chunk = min(available,requested-len(written))
            written.extend(buffer[cursor:cursor+chunk])
            cursor += chunk
            available -= chunk
            remaining = requested-len(written)
            if not remaining: break
            if line or remaining >= capacity:
                chunk = remaining
                if not line and chunk > 512: chunk -= chunk % 512
                data = reader.read('read',chunk)
                if data is None:
                    flags |= 0x20
                    break
                if not data:
                    flags |= 0x10
                    break
                written.extend(data)
            else:
                buffer = refill()
                if not buffer: break
    else:
        while len(written) < requested:
            if not available:
                buffer = refill()
                if not buffer: break
            character = buffer[cursor]
            cursor += 1
            available -= 1
            if character == 13:
                if not available:
                    buffer = refill()
                    if not buffer: break
                character = buffer[cursor]
                cursor += 1
                available -= 1
            if character == 26:
                flags |= 0x10
                break
            written.append(character)
    return bytes(written), cursor, available, flags, events+reader.events, reader.cursor


def exercise(body, case):
    payload, buffered, capacity, line, fault, binary, size, count, has_buffer = case
    expected, cursor, available, flags, events, file_cursor = oracle(*case)
    cpu = Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0,0x400000)
    cpu.mem_write(0x1000,pack('<QQQQ',0,0x00cf9a000000ffff,0x00cf92000000ffff,0x00cf92100000ffff))
    cpu.reg_write(UC_X86_REG_GDTR,(0,0x1000,31,0))
    for reg,value in ((UC_X86_REG_DS,0x10),(UC_X86_REG_SS,0x10),(UC_X86_REG_ES,0x18)):
        cpu.reg_write(reg,value)
    cpu.mem_write(BASE,body)
    cpu.mem_write(STACK-128,b'\x93'*168)
    cpu.mem_write(STACK,pack('<I',STOP))
    initial_flags = 1 | (0x40 if binary else 0) | (0x400 if line else 0)
    initial = pack('<6I',BUFFER,buffered,BUFFER if has_buffer else 0,initial_flags,7,capacity)
    cpu.mem_write(STREAM-8,b'leftleft'+initial+b'edgeedge')
    cpu.mem_write(DEST-8,b'leftleft'+b'\xa5'*4096+b'edgeedge')
    cpu.mem_write(BUFFER-8,b'leftleft'+payload[:buffered]+b'\x79'*(4096-buffered)+b'edgeedge')
    for reg,value in ((UC_X86_REG_EAX,DEST),(UC_X86_REG_EDX,size),(UC_X86_REG_EBX,count),
                      (UC_X86_REG_ECX,STREAM),(UC_X86_REG_ESP,STACK)):
        cpu.reg_write(reg,value)
    for reg,value in zip(SAVED,POISON): cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_EFLAGS,0xad7)
    reader = Reader(payload,buffered if has_buffer else 0,capacity,line,fault)
    actual_events = []
    def callback(machine,address,_size,_data):
        assert machine.reg_read(UC_X86_REG_ESP) == STACK-32
        ret = unpack('<I',machine.mem_read(STACK-32,4))[0]
        assert ret in (BASE+0x45,BASE+0xf2,BASE+0x137,BASE+0x157,BASE+0x184)
        if address == ALLOCATE:
            assert machine.reg_read(UC_X86_REG_EAX) == STREAM
            actual_events.append(('allocate',))
            # Successful allocation for a pre-detected mode and nonzero capacity.
            machine.mem_write(STREAM,pack('<3I',BUFFER,0,BUFFER))
            machine.mem_write(STREAM+12,pack('<I',initial_flags | 8))
            machine.reg_write(UC_X86_REG_EAX,BUFFER)
        elif address == READ:
            fd,dest,request = (machine.reg_read(r) for r in (UC_X86_REG_EAX,UC_X86_REG_EDX,UC_X86_REG_EBX))
            assert fd == 7 and dest == DEST+unpack('<I',machine.mem_read(STACK-16,4))[0]
            data = reader.read('read',request)
            if data: machine.mem_write(dest,data)
            machine.reg_write(UC_X86_REG_EAX,0xffffffff if data is None else len(data))
            machine.reg_write(UC_X86_REG_EBX,0xdeadbeef)
            machine.reg_write(UC_X86_REG_EDX,0x12345678)
        else:
            assert address == FILL and machine.reg_read(UC_X86_REG_EAX) == STREAM
            data = reader.read('fill',1 if line else capacity)
            machine.mem_write(STREAM,pack('<II',BUFFER,0 if data is None else len(data)))
            old_flags = unpack('<I',machine.mem_read(STREAM+12,4))[0]
            if data: machine.mem_write(BUFFER,data)
            elif data is None: old_flags |= 0x20
            else: old_flags |= 0x10
            machine.mem_write(STREAM+12,pack('<I',old_flags))
            machine.reg_write(UC_X86_REG_EAX,0 if data is None else len(data))
        machine.reg_write(UC_X86_REG_EFLAGS,0x202)
    for address in (ALLOCATE,READ,FILL):
        cpu.mem_write(address,b'\xc3')
        cpu.hook_add(UC_HOOK_CODE,callback,begin=address,end=address)
    cpu.emu_start(BASE,STOP,count=30000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_EAX) == len(expected)//size
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK+4
    assert all(cpu.reg_read(r)==v for r,v in zip(SAVED,POISON))
    assert cpu.reg_read(UC_X86_REG_DS)==0x10 and cpu.reg_read(UC_X86_REG_ES)==0x18
    assert cpu.mem_read(DEST-8,4112) == b'leftleft'+expected+b'\xa5'*(4096-len(expected))+b'edgeedge'
    final_stream = pack('<6I',BUFFER+cursor,available,BUFFER,flags,7,capacity)
    assert cpu.mem_read(STREAM-8,40) == b'leftleft'+final_stream+b'edgeedge'
    assert cpu.mem_read(STACK-128,88) == b'\x93'*88
    assert cpu.mem_read(STACK+4,36) == b'\x93'*36
    assert actual_events+reader.events == events and reader.cursor == file_cursor


def check(image, obj):
    body = bind_fread(image, obj)
    binary_payload = bytes((i*73+19)&255 for i in range(3000))
    cases = []
    for size,count,buffered,capacity in ((1,3,5,128),(2,3,2,128),(3,43,0,128),
                                       (1,511,0,512),(1,512,0,512),(1,513,0,512),
                                       (3,343,5,128),(7,200,17,1024)):
        for line,fault,has_buffer in product((False,True),(-3,-2,0,1),(False,True)):
            cases.append((binary_payload,buffered,capacity,line,fault,True,size,count,has_buffer))
    for payload in (b'AbCdEf',b'Ab\r\nCd',b'Ab\rXCd',b'Ab\x1aCd',b'Ab\r',b'\r\n\r\n',b'A\r\x1aZ',b'Ab\r\x1aZ',b'\x80\xff\r\nZ'):
        for buffered,line,fault,has_buffer in product((0,1), (False,True),(-3,0),(False,True)):
            cases.append((payload,buffered,3,line,fault,False,2,4,has_buffer))
    for case in cases:
        for code in (image[RAW:RAW+SIZE],body): exercise(code,case)
    copies, mutants = check_object(image, obj, body)
    # Catch accidental use of the old private EDI cache in the request store.
    mutant=bytearray(body);assert mutant[0x57:0x5b]==bytes.fromhex('895c2408')
    mutant[0x58]=0x7c
    try: exercise(bytes(mutant),cases[0])
    except AssertionError: pass
    else: raise AssertionError('EBX-to-EDI store mutation escaped the oracle')
    check_eof_flags(body[0x19f:0x1a2])
    print(f'PASS: 458 exact fread bytes, {len(cases)} original/C cases, {copies} segmented copies, '
          f'{mutants} object negatives and request store negative, allocation/read/refill modeled')


def check_eof_flags(code):
    registers=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
               UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)
    for value in (0,1,13,25,26,27,128,255,256,0xffffff1a,0x80000000,0xffffffff):
        cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000)
        cpu.mem_write(BASE+0x19f,code)
        before=[value,0x11223344,0x22334455,DEST,0xaabb1122,0xaabb2233,STREAM,STACK]
        for reg,initial in zip(registers,before): cpu.reg_write(reg,initial)
        cpu.reg_write(UC_X86_REG_EFLAGS,0xad7)
        cpu.emu_start(BASE+0x19f,BASE+0x1a2,count=1)
        assert [cpu.reg_read(reg) for reg in registers]==before
        result=(value-26)&0xffffffff
        flags=int(value<26)|(int((result&255).bit_count()%2==0)<<2)
        flags|=(value^26^result)&16
        flags|=(int(result==0)<<6)|((result>>31)<<7)
        flags|=int(bool((value^26)&(value^result)&0x80000000))<<11
        assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==flags



if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
