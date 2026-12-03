"""Verify the placed fwrite entry and original shared return, with I/O calls modeled."""
import argparse
from unittest.mock import patch
from check_runtime_copy_interiors import mutate_code
from le_fixups import read_le_fixups
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES,
                           LEAF_SECTION_BRANCHES, FWRITE_ENTRY_PARTS, bind_leaf_details, verify_leaf_relocations)
from itertools import product
from pathlib import Path
from struct import pack,unpack
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EFLAGS,
)

ENTRY,END,TEXT,TAIL,STOP=0x60944,0x609aa,0x60aa0,0x60b24,0x3fff00
STREAM,SOURCE,STACK,BUFFER=0x380000,0x390000,0x3ff000,0x3b0000
SAVED=(UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX)


def exercise(code,tail,flags,size,count,has_buffer,change_flags):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000)
    cpu.mem_write(ENTRY,code);cpu.mem_write(TAIL,tail)
    initial=bytearray(pack('<6I',0x3b0010,19,BUFFER if has_buffer else 0,flags,7,128)+b'inline!!')
    expected=bytearray(initial)
    cpu.mem_write(STREAM-8,b'leftleft'+initial+b'edgeedge')
    cpu.mem_write(SOURCE-8,b'leftleft'+b'\x79'*32+b'edgeedge')
    cpu.mem_write(STACK-128,b'\x93'*144);cpu.mem_write(STACK,pack('<I',STOP))
    for reg,value in zip(REGS,(SOURCE,count,STREAM,size)):cpu.reg_write(reg,value)
    for i,reg in enumerate(SAVED):cpu.reg_write(reg,0xaabb0000+i)
    cpu.reg_write(UC_X86_REG_ESP,STACK)
    events=[]
    def callback(machine,address,_size,_data):
        arg=machine.reg_read(UC_X86_REG_EAX)
        if address==0x6468e:
            assert arg==4;events.append(('errno',arg));machine.reg_write(UC_X86_REG_EAX,0x12345678)
        else:
            assert arg==STREAM;events.append(('allocate',arg))
            machine.mem_write(STREAM+8,pack('<I',BUFFER));pack_into(8,BUFFER)
            if change_flags:
                machine.mem_write(STREAM+12,pack('<I',flags^0x30));pack_into(12,flags^0x30)
            machine.reg_write(UC_X86_REG_EAX,BUFFER)
    def pack_into(offset,value):expected[offset:offset+4]=pack('<I',value)
    for address in (0x6468e,0x64932):
        cpu.mem_write(address,b'\xc3');cpu.hook_add(UC_HOOK_CODE,callback,begin=address,end=address)
    for end in (END,TEXT):
        cpu.hook_add(UC_HOOK_CODE,lambda m,a,s,d:m.emu_stop(),begin=end,end=end)
    cpu.emu_start(ENTRY,STOP,count=200)
    requested=(size*count)&0xffffffff
    writable=bool(flags&2)
    returns=not writable or requested==0
    if not writable:
        expected[12]|=0x20
        assert events==[('errno',4)]
    elif requested==0:assert events==[]
    else:assert events==([] if has_buffer else [('allocate',STREAM)])
    prior_status=unpack('<I',expected[12:16])[0]
    if not returns: expected[12] &= 0xcf
    assert cpu.mem_read(STREAM-8,len(initial)+16)==b'leftleft'+expected+b'edgeedge'
    assert cpu.mem_read(SOURCE-8,48)==b'leftleft'+b'\x79'*32+b'edgeedge'
    assert cpu.mem_read(STACK-128,88)==b'\x93'*88
    assert cpu.mem_read(STACK+4,12)==b'\x93'*12
    if returns:
        assert cpu.reg_read(UC_X86_REG_EIP)==STOP and cpu.reg_read(UC_X86_REG_ESP)==STACK+4
        assert cpu.reg_read(UC_X86_REG_EAX)==0
        assert all(cpu.reg_read(reg)==0xaabb0000+i for i,reg in enumerate(SAVED))
    else:
        assert cpu.reg_read(UC_X86_REG_EIP)==(END if prior_status&0x40 else TEXT) and cpu.reg_read(UC_X86_REG_ESP)==STACK-36
        current=unpack('<I',expected[12:16])[0]
        assert tuple(cpu.reg_read(reg) for reg in REGS)==(prior_status&0x30,requested,STREAM,(size&0xffffff00)|(current&255))
        assert cpu.reg_read(UC_X86_REG_ESI)==0
        assert cpu.reg_read(UC_X86_REG_EDI)==0xaabb0001 and cpu.reg_read(UC_X86_REG_EBP)==STREAM
        assert cpu.mem_read(STACK-36,8)==pack('<II',size,SOURCE)
        assert cpu.mem_read(STACK-28,16)==pack('<IIII',prior_status&0x30,0,requested if prior_status&0x40 else 0x93939393,0x93939393)
        assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8c5 == (0 if prior_status&0x40 else 0x44)
        assert cpu.mem_read(STACK-12,12)==pack('<III',0xaabb0002,0xaabb0001,0xaabb0000)


def mutate_private_external(blob):
    result, at, changed = bytearray(), 0, False
    while at < len(blob):
        kind, length = blob[at], int.from_bytes(blob[at+1:at+3], 'little')
        record = bytearray(blob[at:at+3+length])
        if kind == 0x8c and b'fputc_' in record[3:-1]:
            record[3:-1] = record[3:-1].replace(b'fputc_', b'puts__')
            record[-1] = (-sum(record[:-1])) & 255
            changed = True
        result.extend(record); at += 3 + length
    assert changed and at == len(blob)
    return bytes(result)


def check(executable, obj):
    raw,size=0x85f44,102
    code=bytearray(size);covered=set()
    pointers=read_le_fixups(executable)['pointers']
    for symbol,(_a,_b,at) in FWRITE_ENTRY_PARTS.items():
        part,refs=bind_leaf_details(obj,symbol,DATA_OFFSETS,address=ENTRY+at,functions=FUNCTION_ADDRESSES)
        assert len(part)==_b-_a and part==executable[raw+at:raw+at+len(part)]
        verify_leaf_relocations(part,refs,pointers,ENTRY+at)
        sites=set(range(at,at+len(part)));assert not sites&covered
        covered.update(sites);code[at:at+len(part)]=part
    assert covered==set(range(size)) and code==executable[raw:raw+size]
    code=bytes(code)
    tail = executable[TAIL+0x25600:TAIL+0x25600+7]
    assert tail == bytes.fromhex('83c4185d5f5ec3')
    cases = list(product((0,1,2,0x42,0xfffffff2),
                        ((0,3),(4,0),(1,3),(4,7),(65536,65536),(0xffffffff,2),(0x80000000,2)),
                        (False,True),(False,True)))
    for flags,args,has_buffer,change_flags in cases:
        for body in (executable[raw:raw+size], code):
            exercise(body, tail, flags, *args, has_buffer, change_flags)
    for offset, replacement in ((102,0x80),(483,0xcb)):
        try:
            bind_leaf_details(mutate_code(obj,offset,replacement), 'fwrite_header_', DATA_OFFSETS,
                              address=ENTRY, functions=FUNCTION_ADDRESSES)
        except ValueError as error:
            assert str(error) == 'Compiler private context digest differs', str(error)
        else: raise AssertionError('Excluded private CODE mutation accepted')
    try:
        bind_leaf_details(mutate_private_external(obj), 'fwrite_header_', DATA_OFFSETS,
                          address=ENTRY, functions=FUNCTION_ADDRESSES)
    except ValueError as error:
        assert str(error) == 'Compiler context fixup records differ', str(error)
    else: raise AssertionError('Excluded private call target mutation accepted')
    compiler_size, placed_size, targets = LEAF_SECTION_BRANCHES['fwrite_']
    wrong_targets = dict(targets)
    opcode, compiled_target, placed_target = wrong_targets[0x20]
    wrong_targets[0x20] = (opcode, compiled_target - 1, placed_target)
    branches = (compiler_size, placed_size, wrong_targets)
    with patch.dict(LEAF_SECTION_BRANCHES, {'fwrite_':branches}):
        try:
            bind_leaf_details(obj, 'fwrite_header_', DATA_OFFSETS,
                              address=ENTRY, functions=FUNCTION_ADDRESSES)
        except ValueError as error:
            assert str(error) == 'Section branch compiler target differs', str(error)
        else: raise AssertionError('Wrong compiler continuation accepted')
    print(f'PASS: {size} exact entry bytes, typed LE checked, {len(cases)} original/C cases with shared return, 4 context/continuation negatives; I/O bodies modeled')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('object',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.object.read_bytes())
