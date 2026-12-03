"""Check fwrite's direct binary dispatch; descriptor writes are ABI-modeled."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack
from unittest.mock import patch

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EIP, UC_X86_REG_EFLAGS,
)
from check_runtime_copy_interiors import mutate_code
from check_fwrite_header import mutate_private_external
from le_fixups import read_le_fixups
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, FWRITE_BINARY_PARTS,
                           LEAF_SECTION_BRANCHES, bind_leaf_details, verify_leaf_relocations)

BASE, START, STOP, ADVANCE = 0x60944, 0x609aa, 0x60a08, 0x60a6c
STREAM, SOURCE, BUFFER, STACK = 0x310000, 0x320000, 0x330000, 0x3ff000
WRITE, ERRNO = FUNCTION_ADDRESSES['write_'], FUNCTION_ADDRESSES['set_errno_']


def exercise(code, buffered, capacity, remaining, outcome, flags):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(START, code)
    cpu.mem_write(WRITE, b'\xc3')
    cpu.mem_write(ERRNO, b'\xc3')
    stream = pack('<6I', BUFFER, buffered, BUFFER, flags, 7, capacity)
    cpu.mem_write(STREAM - 8, b'leftleft' + stream + b'edgeedge')
    frame = pack('<6I', 3, SOURCE, 0x30, 17, remaining, 0x778899aa)
    cpu.mem_write(STACK - 128, b'\x93' * 176)
    cpu.mem_write(STACK, frame)
    payload = bytes(range(128))
    cpu.mem_write(SOURCE - 8, b'leftleft' + payload + b'edgeedge')
    cpu.mem_write(BUFFER - 8, b'leftleft' + payload + b'edgeedge')
    for reg, value in ((UC_X86_REG_EAX,0xdeadcafe), (UC_X86_REG_EBX,0xaabbccdd),
                       (UC_X86_REG_ECX,0x13572468), (UC_X86_REG_EDX,0x24681357),
                       (UC_X86_REG_ESI,0x1234abcd), (UC_X86_REG_EDI,0x5678dcba),
                       (UC_X86_REG_EBP,STREAM), (UC_X86_REG_ESP,STACK)):
        cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_EFLAGS, 0xad7)
    direct = buffered == 0 and remaining >= capacity
    chunk = (remaining & ~511) or remaining
    result = {'full':chunk, 'short':chunk-1, 'error':-1}[outcome]
    expected_flags = flags | (0x20 if direct and outcome != 'full' else 0)
    events = []

    def called(machine, address, _size, _data):
        if address not in (WRITE, ERRNO):
            return
        assert machine.reg_read(UC_X86_REG_ESP) == STACK - 4
        if address == WRITE:
            assert not events
            assert tuple(machine.reg_read(reg) for reg in
                         (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX)) == (7,SOURCE,chunk)
            assert machine.mem_read(STACK-4,4) == pack('<I',0x609de)
            events.append(('write',7,SOURCE,chunk))
            # The declared callee may destroy both argument registers and flags.
            machine.reg_write(UC_X86_REG_EAX,result & 0xffffffff)
            machine.reg_write(UC_X86_REG_EBX,0xbad0babe)
            machine.reg_write(UC_X86_REG_EDX,0xbad0dead)
            machine.reg_write(UC_X86_REG_EFLAGS,0x202)
        else:
            assert events == [('write',7,SOURCE,chunk)] and outcome == 'short' and chunk != 0
            assert machine.reg_read(UC_X86_REG_EAX) == 12
            assert machine.mem_read(STACK-4,4) == pack('<I',0x60a00)
            assert machine.mem_read(STREAM+12,4) == pack('<I',flags)
            events.append(('errno',12))
            machine.reg_write(UC_X86_REG_EAX,0x12345678)
            machine.reg_write(UC_X86_REG_EFLAGS,0x202)

    cpu.hook_add(UC_HOOK_CODE, called)
    end = ADVANCE if direct else STOP
    cpu.emu_start(START,end,count=100)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert events == ([('write',7,SOURCE,chunk)] + ([('errno',12)] if outcome == 'short' and chunk != 0 else []) if direct else [])
    expected_frame = frame[:20] + pack('<I',chunk) if direct else frame
    assert cpu.mem_read(STACK,24) == expected_frame
    assert cpu.mem_read(STACK-128,124) == b'\x93'*124
    assert cpu.mem_read(STACK+24,24) == b'\x93'*24
    assert cpu.mem_read(STREAM-8,40) == b'leftleft'+stream[:12]+pack('<I',expected_flags)+stream[16:]+b'edgeedge'
    for address in (SOURCE,BUFFER):
        assert cpu.mem_read(address-8,144) == b'leftleft'+payload+b'edgeedge'
    assert tuple(cpu.reg_read(reg) for reg in (UC_X86_REG_ECX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)) == (0x13572468,0x1234abcd,0x5678dcba,STREAM,STACK)
    if direct:
        assert cpu.reg_read(UC_X86_REG_EBX) == 0xbad0babe
        assert cpu.reg_read(UC_X86_REG_EDX) == 0xbad0dead
        assert cpu.reg_read(UC_X86_REG_EAX) == (0x12345678 if outcome == 'short' and chunk != 0 else result & 0xffffffff)
    else:
        assert cpu.reg_read(UC_X86_REG_EAX) == (capacity-buffered) & 0xffffffff
        assert cpu.reg_read(UC_X86_REG_EBX) == 0xaabbccdd
        assert cpu.reg_read(UC_X86_REG_EDX) == 0x24681357


def check(image,obj):
    code, covered = bytearray(94),set()
    pointers = read_le_fixups(image)['pointers']
    for symbol,(a,b,at) in FWRITE_BINARY_PARTS.items():
        part,refs = bind_leaf_details(obj,symbol,DATA_OFFSETS,address=BASE+at,functions=FUNCTION_ADDRESSES)
        assert part == image[0x85f44+at:0x85f44+at+len(part)] and len(part)==b-a
        verify_leaf_relocations(part,refs,pointers,BASE+at)
        assert not refs
        sites=set(range(at-0x66,at-0x66+len(part)))
        assert not sites & covered
        covered.update(sites)
        code[at-0x66:at-0x66+len(part)] = part
    assert covered == set(range(94))
    original=image[0x85faa:0x86008]
    assert code == original
    counts=((0,0,0),(0,0,1),(0,1,1),(0,128,127),(0,128,128),
            (0,128,511),(0,128,512),(0,512,513),(0,512,1023),
            (0,512,1024),(0,1024,1023),(0,1,0xffff),(0,1,0x10001),
            (1,128,1024),(127,128,1024),(128,128,1024),
            (0,0x80000000,0x7fffffff),(0,0x80000000,0x80000201))
    cases=tuple(product(counts,('full','short','error'),(0xabcd8242,0xabcd8262)))
    for (buffered,capacity,remaining),outcome,flags in cases:
        for body in (original,bytes(code)):
            exercise(body,buffered,capacity,remaining,outcome,flags)
    symbol='fwrite_binary_dispatch_'
    for corrupted in (mutate_code(obj,0,0x52), mutate_code(obj,483,0xcb), mutate_private_external(obj)):
        try:
            bind_leaf_details(corrupted,symbol,DATA_OFFSETS,address=BASE+0x92,functions=FUNCTION_ADDRESSES)
        except ValueError as error:
            assert str(error) in ('Compiler private context digest differs','Compiler context fixup records differ'),str(error)
        else:
            raise AssertionError('Private compiler context mutation accepted')
    total,placed,targets=LEAF_SECTION_BRANCHES['fwrite_']
    for offset in (0xa3,0xac):
        wrong=dict(targets)
        opcode,target,destination=wrong[offset]
        wrong[offset]=(opcode,target-1,destination)
        with patch.dict(LEAF_SECTION_BRANCHES,{'fwrite_':(total,placed,wrong)}):
            try:
                bind_leaf_details(obj,symbol,DATA_OFFSETS,address=BASE+0x92,functions=FUNCTION_ADDRESSES)
            except ValueError as error:
                assert str(error)=='Section branch compiler target differs',str(error)
            else:
                raise AssertionError('Wrong compiler continuation accepted')
    print(f'PASS: 94 exact bytes, typed LE checked, {len(cases)} original/C dispatch cases, 5 context negatives; writes modeled')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('object',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.object.read_bytes())
