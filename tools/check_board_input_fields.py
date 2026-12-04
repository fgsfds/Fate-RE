"""Check packed input stores and their placement around the owner index update."""
import argparse
from pathlib import Path
from struct import pack
from unittest.mock import patch
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import *
from le_fixups import read_le_fixups
from verify_c_leaf import BOARD_INPUT_FIELD_PARTS,DATA_OFFSETS,FUNCTION_ADDRESSES,bind_leaf_details,verify_leaf_relocations
from verify_c_suite import verify_group_layout
from check_board_initial_state import compose as compose_indices,mapped,exercise,BASE,END,DATA,STACK
from check_runtime_copy_interiors import mutate_code,mutate_external


def bind_fields(image,obj):
    verify_group_layout(obj,76,[('clear_board_input_fields_',0)])
    pointers=read_le_fixups(image)['pointers'];pieces={};sites=0
    for name,(a,b,at) in BOARD_INPUT_FIELD_PARTS.items():
        code,refs=bind_leaf_details(obj,name,DATA_OFFSETS,address=BASE+at,functions=FUNCTION_ADDRESSES)
        verify_leaf_relocations(code,refs,pointers,BASE+at)
        assert code==image[BASE+at+0x25600:BASE+at+0x25600+b-a],'Placed input fields differ'
        pieces[name]=code;sites+=len(refs)
    assert sum(map(len,pieces.values()))==75 and sites==12
    return pieces


def projections(image,pieces):
    code=bytearray();pointers=read_le_fixups(image)['pointers']
    for name,piece in pieces.items():
        at=BASE+BOARD_INPUT_FIELD_PARTS[name][2];part=bytearray(piece)
        for site,target in pointers.items():
            if at<=site<at+len(piece):part[site-at:site-at+4]=pack('<I',target)
        code.extend(part)
    regs=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)
    cases=0
    for index in (0,1,15):
        for value in (0,1,0x12345678,0xffffffff,0x80000000):
            cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(0x10000,bytes(code));memory=bytearray(b'\xa5'*0x290000);cpu.mem_write(DATA,bytes(memory))
            for base in (0x55b6c,0x5ac8c,0x5ac3c):memory[base+index*5:base+index*5+5]=bytes([value&255])*3+pack('<H',value&0xffff)
            state=(index*5,0x11223344,0x22334455,value,0x44556677,0x55667788,0x66778899,STACK)
            for reg,initial in zip(regs,state):cpu.reg_write(reg,initial)
            cpu.reg_write(UC_X86_REG_EFLAGS,0xad7);cpu.emu_start(0x10000,0x10000+75,count=12)
            assert tuple(cpu.reg_read(r) for r in regs)==state
            assert cpu.reg_read(UC_X86_REG_EFLAGS)==0xad7
            assert cpu.mem_read(DATA,len(memory))==memory,'Packed-field memory or canaries differ'
            cases+=1
    return cases


def check(image,obj,initial,indices):
    result=bytearray(compose_indices(image,initial,indices));pieces=bind_fields(image,obj)
    for name,code in pieces.items():
        at=BOARD_INPUT_FIELD_PARTS[name][2];result[at:at+len(code)]=code
    assert result==image[BASE+0x25600:END+0x25600]
    starts=((16,768,0,15,1000,0xffffffff,0),(0x12345678,0xdead1111,0xdead2222,0xdead3333,0x44556677,0x55667788,0x66778899),(0xffffffff,)*7)
    cases=[(seed,values,value) for seed in (17,165,254) for values,value in zip(starts,(0xdeadbeef,0,0x80000000))]
    for case in cases:exercise(mapped(image,bytes(result)),*case)
    count=projections(image,pieces);negatives=0
    for corrupt in (mutate_code(obj,75,0xcb),mutate_external(obj,b'_board_init_current_input',b'_board_init_current_inpuu')):
        try:bind_fields(image,corrupt)
        except ValueError as error:assert str(error) in ('Compiler private context digest differs','Compiler context fixup records differ'),str(error)
        else:raise AssertionError('Private input-field context mutation accepted')
        negatives+=1
    with patch.dict(DATA_OFFSETS,{'_board_init_current_input':DATA_OFFSETS['_board_init_current_input']+5}):
        try:bind_fields(image,obj)
        except ValueError as error:assert str(error).startswith('Original LE relocation sites or targets differ'),str(error)
        else:raise AssertionError('Wrong input array DATA accepted')
    negatives+=1
    for name,offset,value in (('board_input_first_fields_',1,0xb0),('board_input_other_fields_',38,0x98)):
        wrong=dict(pieces);bad=bytearray(wrong[name]);bad[offset]=value;wrong[name]=bytes(bad)
        try:projections(image,wrong)
        except AssertionError:pass
        else:raise AssertionError('Wrong byte/word source escaped projection oracle')
        negatives+=1
    print(f'PASS:75 native field bytes,12 typed LE,{len(cases)} full phase cases,243 DATA/35 index ordered writes,{count} unsigned-value/register projections,{negatives} negatives; viewport modeled')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('executable','fields','initial','indices'):p.add_argument(name,type=Path)
    a=p.parse_args();check(a.executable.read_bytes(),a.fields.read_bytes(),a.initial.read_bytes(),a.indices.read_bytes())
