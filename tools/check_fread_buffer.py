"""Verify composed fread with modeled allocation, descriptor reads and refill."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack, unpack
from unittest.mock import patch
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EIP, UC_X86_REG_EFLAGS, UC_X86_REG_DS, UC_X86_REG_ES,
    UC_X86_REG_SS, UC_X86_REG_GDTR,
)
from check_fread_header import bind_entry
from check_runtime_copy_interiors import mutate_code, mutate_external, add_prefix_fixup
from le_fixups import read_le_fixups
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, FREAD_BUFFER_PARTS, FREAD_TEXT_PARTS, FREAD_EOF_PARTS,
                           LEAF_SECTION_BRANCHES, LEAF_CODE_SLICES, bind_leaf_details, verify_leaf_relocations)

BASE, RAW, SIZE = 0x60638, 0x85c38, 458
STACK, STREAM, DEST, BUFFER, STOP = 0x3ff000, 0x380000, 0x320010, 0x330010, 0x2000
ERRNO, ALLOCATE, READ, FILL = 0x6468e, 0x64932, 0x649a9, 0x64a80
SAVED = (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
POISON = (0xaabb1122, 0xaabb2233, 0xaabb3344)


def compose(image, obj, entry_obj, copy_obj, text_obj, eof_obj):
    result = bytearray(image[RAW:RAW + SIZE])
    result[:56] = bind_entry(image, entry_obj)
    pointers = read_le_fixups(image)['pointers']
    copy, refs = bind_leaf_details(copy_obj, 'fread_buffer_copy_', {}, address=BASE+0x79)
    verify_leaf_relocations(copy, refs, pointers, BASE+0x79)
    assert copy == result[0x79:0x8f]
    result[0x79:0x8f] = copy
    covered = set()
    for symbol, (a, b, at) in FREAD_BUFFER_PARTS.items():
        part, refs = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=BASE+at,
                                      functions=FUNCTION_ADDRESSES)
        assert len(part) == b-a and not refs
        verify_leaf_relocations(part, refs, pointers, BASE+at)
        positions = set(range(at, at+len(part)))
        assert not covered & positions
        covered.update(positions)
        result[at:at+len(part)] = part
    expected = set(range(0x38,0x57)) | set(range(0x5b,0x79))
    expected |= set(range(0x8f,0x144)) | set(range(0x1b8,0x1ca))
    assert covered == expected and len(covered) == 260
    assert result == image[RAW:RAW+SIZE], 'Placed fread buffer branch target differs'
    covered |= set(range(56)) | set(range(0x79,0x8f))
    for parts,context in ((FREAD_TEXT_PARTS,text_obj),(FREAD_EOF_PARTS,eof_obj)):
        for symbol,(a,b,at) in parts.items():
            code,refs = bind_leaf_details(context,symbol,DATA_OFFSETS,address=BASE+at,
                                         functions=FUNCTION_ADDRESSES)
            assert len(code)==b-a and not refs
            verify_leaf_relocations(code,refs,pointers,BASE+at)
            sites=set(range(at,at+len(code)))
            assert not sites & covered, 'Overlapping fread text placement'
            covered |= sites
            result[at:at+len(code)] = code
    assert covered == set(range(SIZE)), 'Incomplete native fread coverage'
    assert result == image[RAW:RAW+SIZE], 'Placed fread text branch target differs'
    return bytes(result)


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


def check(image,obj,entry_obj,copy_obj,text_obj,eof_obj):
    body = compose(image,obj,entry_obj,copy_obj,text_obj,eof_obj)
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
    for corrupt in (mutate_code(obj,0,0x52),mutate_code(obj,470,0xcb),
                    mutate_external(obj,b'fill_buffer_',b'kill_buffer_')):
        try: compose(image,corrupt,entry_obj,copy_obj,text_obj,eof_obj)
        except ValueError as error:
            assert str(error) in ('Compiler private context digest differs','Compiler context fixup records differ'),str(error)
        else: raise AssertionError('Private fread buffer context mutation accepted')
    total,placed,targets = LEAF_SECTION_BRANCHES['fread_buffer_context_']
    for site in targets:
        for field in (1,2):
            wrong=dict(targets);entry=list(wrong[site]);entry[field]+=1;wrong[site]=tuple(entry)
            with patch.dict(LEAF_SECTION_BRANCHES,{'fread_buffer_context_':(total,placed,wrong)}):
                try: compose(image,obj,entry_obj,copy_obj,text_obj,eof_obj)
                except (AssertionError,ValueError) as error:
                    assert str(error)==('Section branch compiler target differs' if field==1 else 'Placed fread buffer branch target differs'),str(error)
                else: raise AssertionError('Incorrect fread buffer branch metadata accepted')
    for context,mutants in ((text_obj,(mutate_code(text_obj,0x14e,0x88),
                                      mutate_code(text_obj,475,0xcb),
                                      mutate_external(text_obj,b'fill_buffer_',b'kill_buffer_'))),
                            (eof_obj,(mutate_code(eof_obj,3,0x90),
                                     mutate_code(eof_obj,11,0xcb),add_prefix_fixup(eof_obj)))):
        for corrupt in mutants:
            try: compose(image,obj,entry_obj,copy_obj,
                         corrupt if context is text_obj else text_obj,
                         corrupt if context is eof_obj else eof_obj)
            except ValueError as error:
                assert str(error) in ('Compiler private context digest differs','Compiler context fixup records differ'),str(error)
            else: raise AssertionError('Private text/predicate context mutation accepted')
    total,placed,targets = LEAF_SECTION_BRANCHES['fread_text_context_']
    for site in targets:
        for field in (1,2):
            wrong=dict(targets);entry=list(wrong[site]);entry[field]+=1;wrong[site]=tuple(entry)
            with patch.dict(LEAF_SECTION_BRANCHES,{'fread_text_context_':(total,placed,wrong)}):
                try: compose(image,obj,entry_obj,copy_obj,text_obj,eof_obj)
                except (AssertionError,ValueError) as error:
                    assert str(error)==('Section branch compiler target differs' if field==1 else 'Placed fread text branch target differs'),str(error)
                else: raise AssertionError('Incorrect fread text branch metadata accepted')
    # Linking the private end-pointer spill would overlap placed saved EBP.
    with patch.dict(FREAD_TEXT_PARTS,{'fread_text_refill_':(0x14e,0x167,0x14a)}), patch.dict(
            LEAF_CODE_SLICES,{'fread_text_refill_':('fread_text_context_',0x14e,0x167,476)}):
        try: compose(image,obj,entry_obj,copy_obj,text_obj,eof_obj)
        except AssertionError as error:
            assert str(error)=='Overlapping fread text placement',str(error)
        else: raise AssertionError('Private end-pointer spill placement accepted')
    # Catch accidental use of the old private EDI cache in the request store.
    mutant=bytearray(body);assert mutant[0x57:0x5b]==bytes.fromhex('895c2408')
    mutant[0x58]=0x7c
    try: exercise(bytes(mutant),cases[0])
    except AssertionError: pass
    else: raise AssertionError('EBX-to-EDI store mutation escaped the oracle')
    check_eof_flags(body[0x19f:0x1a2])
    print(f'PASS:all458 fread bytes native and exact,typed LE,{len(cases)} original/C cases,57 context/branch/frame/store negatives; allocation/read/refill modeled')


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
    for name in ('executable','object','entry_object','copy_object','text_object','eof_object'): parser.add_argument(name,type=Path)
    args=parser.parse_args()
    check(*(getattr(args,name).read_bytes() for name in ('executable','object','entry_object','copy_object','text_object','eof_object')))
