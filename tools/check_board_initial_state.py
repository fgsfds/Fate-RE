"""Check board input/table resets with ordered accesses and the viewport ABI."""
import argparse
from pathlib import Path
from struct import pack
from unittest.mock import patch
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_WRITE
from unicorn.x86_const import *
from check_runtime_copy_interiors import mutate_code,mutate_external
from le_fixups import read_le_fixups
from verify_c_leaf import BOARD_INITIAL_PARTS,BOARD_INITIAL_INDEX_PARTS,DATA_OFFSETS,FUNCTION_ADDRESSES,LEAF_SECTION_BRANCHES,bind_leaf_details,verify_leaf_relocations

BASE=0x27d05;END=0x27e3d;DATA=0x80000;STACK=0x3ff000;VIEWPORT=0x2e52b
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
GLOBALS=(0x770cc,0x770c4,0x3cdc,0x3ce0,0x3ce4,0x3cf2)
COUNTERS=(0x7dece,0x7dec4,0x7dec2,0x7dec6,0x7debe,0x7dec0,0x7debc,0x2bea)


def compose(image,obj,indices):
    result=bytearray(image[BASE+0x25600:END+0x25600]);pointers=read_le_fixups(image)['pointers'];covered=set();sites=0
    for blob,parts in ((obj,BOARD_INITIAL_PARTS),(indices,BOARD_INITIAL_INDEX_PARTS)):
        for name,(a,b,at) in parts.items():
            code,refs=bind_leaf_details(blob,name,DATA_OFFSETS,address=BASE+at,functions=FUNCTION_ADDRESSES)
            verify_leaf_relocations(code,refs,pointers,BASE+at)
            positions=set(range(at,at+len(code)));assert not positions&covered;covered|=positions;sites+=len(refs)
            result[at:at+len(code)]=code
    assert len(covered)==149 and sites==14,(len(covered),sites)
    assert result==image[BASE+0x25600:END+0x25600],'Placed initialization differs'
    return bytes(result)


def mapped(image,code):
    result=bytearray(code)
    for site,target in read_le_fixups(image)['pointers'].items():
        if BASE<=site<END:result[site-BASE:site-BASE+4]=pack('<I',target)
    return bytes(result)


def exercise(code,seed,initial,callee_result,flags=0xad7,cleanup=0,clobber_zero=False):
    memory=bytearray(bytes(((i+seed)%255)+1 for i in range(255))*((0x290000+254)//255));memory=memory[:0x290000]
    before=bytes(memory);events=[]
    def write(offset,size,value):
        memory[offset:offset+size]=value.to_bytes(size,'little');events.append(('w',DATA+offset,size,value))
    def index_write(value):events.append(('w',STACK+4,4,value))
    def index_read(value):events.append(('r',STACK+4,4,value))
    for offset in GLOBALS:write(offset,4,0)
    events.append(('call',VIEWPORT))
    index_write(0)
    for offset,size in ((0x7def7,2),(0x7def6,1),(0x7def4,1),(0x7def5,1)):write(offset,size,0)
    for i in range(16):
        index_read(i);index_read(i)
        for base in (0x55b6c,0x5ac8c,0x5ac3c):write(base+i*5,1,0)
        index_write(i+1)
        for member,size in ((1,1),(2,1),(3,2)):
            for base in (0x55b6c,0x5ac8c,0x5ac3c):write(base+i*5+member,size,0)
    index_read(16);index_write(0)
    for i in range(16):
        index_read(i);index_read(i);write(0x199e4+2*i,2,0xffff);index_write(i+1);write(0x1ba44+2*i,2,0)
    index_read(16);index_read(16)
    for offset in COUNTERS:write(offset,2,0)
    index_write(0);write(0x1ba84,2,0)
    assert sum(e[0]=='w' and DATA<=e[1]<DATA+len(memory) for e in events)==243
    assert sum(e[0]=='w' and e[1]==STACK+4 for e in events)==35
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(BASE,code);cpu.mem_write(DATA,before)
    cpu.mem_write(STACK-64,b'\x93'*128);cpu.mem_write(STACK+4,pack('<I',16))
    for reg,value in zip(REGS,initial):cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_ESP,STACK);cpu.reg_write(UC_X86_REG_EFLAGS,flags)
    cpu.mem_write(VIEWPORT,b'\xc3' if cleanup==0 else b'\xc2'+pack('<H',cleanup));actual=[];calls=[]
    def access(machine,kind,at,n,value,_data):
        if DATA<=at<DATA+len(memory) or at==STACK+4:
            if kind!=UC_MEM_WRITE:value=int.from_bytes(machine.mem_read(at,n),'little')
            actual.append(('w' if kind==UC_MEM_WRITE else 'r',at,n,value))
    def viewport(machine,_address,_size,_data):
        assert machine.reg_read(UC_X86_REG_ESP)==STACK-4
        assert machine.mem_read(STACK-4,4)==pack('<I',BASE+0x2f)
        assert tuple(machine.reg_read(r) for r in (UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX))==(0,0,0)
        assert tuple(machine.reg_read(r) for r in (UC_X86_REG_EAX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP))==(initial[0],initial[4],initial[5],initial[6])
        assert actual==events[:6]
        actual.append(('call',VIEWPORT));calls.append(1)
        machine.reg_write(UC_X86_REG_EAX,callee_result);machine.reg_write(UC_X86_REG_EFLAGS,0xad7)
        if clobber_zero:machine.reg_write(UC_X86_REG_EDX,1)
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,access);cpu.hook_add(UC_HOOK_CODE,viewport,begin=VIEWPORT,end=VIEWPORT)
    cpu.emu_start(BASE,END,count=2000)
    assert cpu.reg_read(UC_X86_REG_EIP)==END and calls==[1]
    assert actual==events,'Ordered input/table accesses differ'
    assert cpu.mem_read(DATA,len(memory))==memory,'Input/table DATA or canaries differ'
    assert tuple(cpu.reg_read(r) for r in REGS)==(32,0,16,0,16,0,16)
    assert cpu.reg_read(UC_X86_REG_ESP)==STACK
    assert cpu.mem_read(STACK,28)==b'\x93'*4+pack('<I',0)+b'\x93'*20
    assert cpu.mem_read(STACK-64,64)==b'\x93'*60+pack('<I',BASE+0x2f)
    assert cpu.mem_read(STACK+28,36)==b'\x93'*36
    # XOR leaves AF undefined; only the architecturally defined flags are checked.
    assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8c5==0x44


def check(image,obj,indices):
    code=compose(image,obj,indices);native=mapped(image,code);original=mapped(image,image[BASE+0x25600:END+0x25600])
    starts=((16,768,0,15,1000,0xffffffff,0),(0x12345678,0xdead1111,0xdead2222,0xdead3333,0x44556677,0x55667788,0x66778899),(0xffffffff,)*7)
    cases=[(seed,values,result) for seed in (17,165,254) for values,result in zip(starts,(0xdeadbeef,0,0x80000000))]
    for case in cases:
        for version in (original,native):exercise(version,*case)
    negatives=0
    for blob,is_index,offsets in ((obj,False,(0x10,0x11c,348)),(indices,True,(0x6f,337))):
        for offset in offsets:
            corrupt=mutate_code(blob,offset,0xcb)
            try:compose(image,obj if is_index else corrupt,corrupt if is_index else indices)
            except ValueError as error:assert str(error)=='Compiler private context digest differs',str(error)
            else:raise AssertionError('Private initialization CODE mutation accepted')
            negatives+=1
        corrupt=mutate_external(blob,b'_board_init_board_state_1ba64',b'_board_init_board_state_1ba65')
        try:compose(image,obj if is_index else corrupt,corrupt if is_index else indices)
        except ValueError as error:assert str(error)=='Compiler context fixup records differ',str(error)
        else:raise AssertionError('Private initialization OMF mutation accepted')
        negatives+=1
    total,placed,targets=LEAF_SECTION_BRANCHES['board_initial_index_context_']
    for site in targets:
        for field in (1,2):
            wrong=dict(targets);entry=list(wrong[site]);entry[field]+=1;wrong[site]=tuple(entry)
            with patch.dict(LEAF_SECTION_BRANCHES,{'board_initial_index_context_':(total,placed,wrong)}):
                try:compose(image,obj,indices)
                except (AssertionError,ValueError) as error:assert str(error)==('Section branch compiler target differs' if field==1 else 'Placed initialization differs'),str(error)
                else:raise AssertionError('Wrong initialization branch accepted')
            negatives+=1
    with patch.dict(DATA_OFFSETS,{'_board_init_teleport_count':DATA_OFFSETS['_board_init_teleport_count']+2}):
        try:compose(image,obj,indices)
        except ValueError as error:assert str(error).startswith('Original LE relocation sites or targets differ'),str(error)
        else:raise AssertionError('Wrong counter DATA accepted')
    negatives+=1
    with patch.dict(FUNCTION_ADDRESSES,{'initialize_board_sprite_state_':VIEWPORT+1}):
        try:compose(image,obj,indices)
        except AssertionError as error:assert str(error)=='Placed initialization differs'
        else:raise AssertionError('Wrong viewport call accepted')
    negatives+=1
    for kwargs in ({'cleanup':4},{'clobber_zero':True}):
        try:exercise(native,*cases[0],**kwargs)
        except AssertionError:pass
        else:raise AssertionError('Wrong viewport ABI escaped oracle')
        negatives+=1
    wrong=bytearray(native);wrong[-4:]=pack('<I',DATA+0x1ba66)
    try:exercise(bytes(wrong),*cases[0])
    except AssertionError:pass
    else:raise AssertionError('Adjacent-block off-by-one escaped oracle')
    negatives+=1
    print(f'PASS:149 native bytes,14 typed LE,{len(cases)} original/C cases,243 DATA/35 index ordered writes,stride5 unaligned words,adjacent table end,owner frame/registers,{negatives} negatives; viewport modeled')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('executable','initial','indices'):p.add_argument(name,type=Path)
    a=p.parse_args();check(a.executable.read_bytes(),a.initial.read_bytes(),a.indices.read_bytes())
