"""Check final board-state spans with an independent ordered-access model."""
import argparse
from pathlib import Path
from struct import pack
from unittest.mock import patch
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_WRITE
from unicorn.x86_const import *
import board_final_state_model as model
from le_fixups import read_le_fixups
from check_runtime_copy_interiors import mutate_code,mutate_external
from verify_c_leaf import BOARD_FINAL_PARTS,BOARD_FINAL_VALUE_PARTS,DATA_OFFSETS,FUNCTION_ADDRESSES,LEAF_SECTION_BRANCHES,bind_leaf_details,verify_leaf_relocations
from verify_c_suite import verify_group_layout
BASE=0x28503;BODY_END=0x28706;END=0x28710;DATA=0x80000;STACK=0x3ff000;STOP=0x10000
SAVED=(UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
SAVE_VALUES=tuple(0x10203040+i*0x1010101 for i in range(6))
RETURNS={model.INIT_CRUSH:0x2850f,model.ACTIVATE_CRUSH:0x2851d,model.FINALIZE:0x286ea}


def compose(image,algorithm,values):
    verify_group_layout(algorithm,522,[('prepare_board_final_state_',0)])
    verify_group_layout(values,524,[('board_final_values_context_',0)])
    result=bytearray(image[BASE+0x25600:END+0x25600]);seen=set();sites=0;pointers=read_le_fixups(image)['pointers']
    for blob,parts in ((algorithm,BOARD_FINAL_PARTS),(values,BOARD_FINAL_VALUE_PARTS)):
        for name,(a,b,at) in parts.items():
            code,refs=bind_leaf_details(blob,name,DATA_OFFSETS,address=BASE+at,functions=FUNCTION_ADDRESSES)
            verify_leaf_relocations(code,refs,pointers,BASE+at)
            positions=set(range(at,at+len(code)));assert not seen&positions;seen|=positions;sites+=len(refs)
            result[at:at+len(code)]=code
    assert len(seen)==173 and sites==15,(len(seen),sites)
    assert result==image[BASE+0x25600:END+0x25600],'Placed final state differs'
    return bytes(result)


def mapped(image,code):
    result=bytearray(code)
    for site,target in read_le_fixups(image)['pointers'].items():
        if BASE<=site<END:result[site-BASE:site-BASE+4]=pack('<I',target)
    return bytes(result)

def exercise(code,initial,stubs,cleanup=0,clobber_final=False,clobber_activation=False,force_df=False):
 expected,eax,trace=model.expected_events(initial,stubs)
 cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(BASE,code);cpu.mem_write(DATA,bytes(initial))
 cpu.mem_write(STACK-64,b'\x93'*192);cpu.mem_write(STACK+28,pack('<7I',*reversed(SAVE_VALUES),STOP))
 for reg,value in zip((UC_X86_REG_EAX,*SAVED),(0xdead1111,0xdead2222,0xdead3333,0xdead4444,0xdead5555,0xdead6666,0xdead7777)):cpu.reg_write(reg,value)
 cpu.reg_write(UC_X86_REG_ESP,STACK);cpu.reg_write(UC_X86_REG_EFLAGS,0xad7)
 for address in RETURNS:cpu.mem_write(address,b'\xc2'+pack('<H',cleanup) if cleanup and address==model.FINALIZE else b'\xc3')
 actual=[];handoff=[]
 def access(machine,kind,address,size,value,_):
  if DATA<=address<DATA+model.DATA_SIZE:
   if kind!=UC_MEM_WRITE:value=int.from_bytes(machine.mem_read(address,size),'little')
   actual.append(('write' if kind==UC_MEM_WRITE else 'read','data',address-DATA,size,value))
  elif address==STACK+4:
   if kind!=UC_MEM_WRITE:value=int.from_bytes(machine.mem_read(address,size),'little')
   actual.append(('write' if kind==UC_MEM_WRITE else 'read','frame',4,size,value))
 def instruction(machine,address,_size,_):
  if address in RETURNS:
   assert machine.reg_read(UC_X86_REG_ESP)==STACK-4
   assert machine.mem_read(STACK-4,4)==pack('<I',RETURNS[address])
   if address==model.INIT_CRUSH:assert machine.reg_read(UC_X86_REG_EBX)==0xdead2222
   if address==model.ACTIVATE_CRUSH:assert machine.reg_read(UC_X86_REG_EBX)==0
   if address==model.FINALIZE:assert machine.reg_read(UC_X86_REG_EDX)==0
   value=machine.reg_read(UC_X86_REG_EAX);actual.append(('call','code',address,4,value))
   if address in stubs:
    data=bytearray(machine.mem_read(DATA,model.DATA_SIZE));stubs[address](data,value if value<0x80000000 else value-0x100000000);machine.mem_write(DATA,bytes(data))
   machine.reg_write(UC_X86_REG_EAX,0xdeadbeef);machine.reg_write(UC_X86_REG_EFLAGS,0x602 if force_df else 0x202)
   if address==model.FINALIZE and clobber_final:machine.reg_write(UC_X86_REG_EDX,1)
   if address==model.ACTIVATE_CRUSH and clobber_activation:machine.reg_write(UC_X86_REG_EBX,1)
  if address==BODY_END:
   assert machine.reg_read(UC_X86_REG_ESP)==STACK
   assert tuple(machine.reg_read(r) for r in (UC_X86_REG_EAX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP))==(eax,0,0,0xffffffff,DATA+model.POSITIONS+12,0xdead7777)
   assert machine.mem_read(STACK,28)==b'\x93'*4+b'\xff'*4+b'\x93'*20
   handoff.append(1)
  if address==STOP:machine.emu_stop()
 cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,access);cpu.hook_add(UC_HOOK_CODE,instruction)
 cpu.emu_start(BASE,0,count=500000)
 if actual!=trace:
  for index,(a,b) in enumerate(zip(actual,trace)):
   if a!=b:raise AssertionError(('First trace mismatch',index,a,b))
  raise AssertionError(('Trace lengths differ',len(actual),len(trace)))
 assert cpu.mem_read(DATA,model.DATA_SIZE)==expected,'Whole DATA differs'
 assert cpu.reg_read(UC_X86_REG_EAX)==eax and tuple(cpu.reg_read(r) for r in SAVED)==SAVE_VALUES
 assert cpu.reg_read(UC_X86_REG_EIP)==STOP and cpu.reg_read(UC_X86_REG_ESP)==STACK+56 and handoff==[1]
 assert cpu.mem_read(STACK-64,64)==b'\x93'*60+pack('<I',RETURNS[model.FINALIZE])
 assert cpu.mem_read(STACK+28,28)==pack('<7I',*reversed(SAVE_VALUES),STOP)
 assert cpu.mem_read(STACK+56,72)==b'\x93'*72
 return len(trace)


def boundary_case(wall_count,capacity=False):
    initial=bytearray(model.DATA_SIZE)
    model.raw_write(initial,model.CURRENT_LEVEL,1,2)
    model.raw_write(initial,model.NUMWALLS,2,wall_count)
    model.raw_write(initial,model.FIRST_PLAYER,2,15)
    model.raw_write(initial,model.PLAYER_SECTOR+30,2,0)
    for address in model.CLOCKS:model.raw_write(initial,address,4,0xfeedcafe)
    if capacity:
        for i in range(64):model.raw_write(initial,model.WALL+i*32+26,2,1)
        for i in range(15):
            base=model.SPRITE+i*44
            for offset,size,value in ((14,2,0x3a6+i%4),(38,2,0xfd03),(40,2,0xab00+i+1)):model.raw_write(initial,base+offset,size,value)
        model.raw_write(initial,model.SPRITE+4095*44+38,2,0x8003)
        model.raw_write(initial,model.SPRITE+4095*44+40,2,0xff01)
        for offset,size,value in ((14,2,4095),(38,2,0x2464),(21,1,255),(8,4,0xfffffff0)):model.raw_write(initial,model.SPRITE+4094*44+offset,size,value)
        model.raw_write(initial,model.HEIGHTS+4095*2,2,-32768)
    def init(data,level):
        assert level==2;model.raw_write(data,model.CURRENT_LEVEL,1,3)
    def activate(data,level):assert level==3
    def finalize(data,sector):
        assert sector==0;model.raw_write(data,model.INTERPOLATIONS,4,0x80000000 if capacity else 0xffffffff)
    return initial,{model.INIT_CRUSH:init,model.ACTIVATE_CRUSH:activate,model.FINALIZE:finalize}


def check(image,algorithm,values):
    code=compose(image,algorithm,values);native=mapped(image,code);original=mapped(image,image[BASE+0x25600:END+0x25600])
    cases=(model.fixture(),boundary_case(0),boundary_case(-1),boundary_case(8192,True));events=[]
    for case in cases:
        events.append(exercise(original,*case));assert exercise(native,*case)==events[-1]
    negatives=0
    for blob,is_values,offsets in ((algorithm,False,(0,0x1c0,521)),(values,True,(0x8,523))):
        for offset in offsets:
            bad=mutate_code(blob,offset,0xcb)
            try:compose(image,algorithm if is_values else bad,bad if is_values else values)
            except ValueError as error:assert str(error)=='Compiler private context digest differs',str(error)
            else:raise AssertionError('Private final CODE mutation accepted')
            negatives+=1
        bad=mutate_external(blob,b'_board_final_actor_clock',b'_board_final_actor_clocm')
        try:compose(image,algorithm if is_values else bad,bad if is_values else values)
        except ValueError as error:assert str(error)=='Compiler context fixup records differ',str(error)
        else:raise AssertionError('Private final OMF mutation accepted')
        negatives+=1
    for context in ('prepare_board_final_state_','board_final_values_context_'):
        total,placed,targets=LEAF_SECTION_BRANCHES[context]
        for site in targets:
            for field in (1,2):
                wrong=dict(targets);entry=list(wrong[site]);entry[field]+=1;wrong[site]=tuple(entry)
                with patch.dict(LEAF_SECTION_BRANCHES,{context:(total,placed,wrong)}):
                    try:compose(image,algorithm,values)
                    except (AssertionError,ValueError) as error:assert str(error)==('Section branch compiler target differs' if field==1 else 'Placed final state differs'),str(error)
                    else:raise AssertionError('Wrong final branch accepted')
                negatives+=1
    with patch.dict(DATA_OFFSETS,{'_board_final_current_level':DATA_OFFSETS['_board_final_current_level']+1}):
        try:compose(image,algorithm,values)
        except ValueError as error:assert str(error).startswith('Original LE relocation sites or targets differ'),str(error)
        else:raise AssertionError('Wrong final DATA accepted')
    negatives+=1
    for name in ('init_crush_bank_','activate_initial_crushers_','finalize_board_state_'):
        with patch.dict(FUNCTION_ADDRESSES,{name:FUNCTION_ADDRESSES[name]+1}):
            try:compose(image,algorithm,values)
            except AssertionError as error:assert str(error)=='Placed final state differs'
            else:raise AssertionError('Wrong final call accepted')
        negatives+=1
    for kwargs in ({'cleanup':4},{'clobber_final':True},{'clobber_activation':True},{'force_df':True}):
        try:exercise(native,*cases[0],**kwargs)
        except AssertionError:pass
        else:raise AssertionError('Wrong final ABI/DF escaped oracle')
        negatives+=1
    wrong=bytearray(native);wrong[0x1ec+1]=0x1d
    try:exercise(bytes(wrong),*cases[0])
    except AssertionError:pass
    else:raise AssertionError('Wrong clock register escaped oracle')
    negatives+=1
    print(f'PASS:173 native bytes,15 typed LE,{len(cases)} original/C cases,{events} ordered events,wrap/high tags/list capacities/descending snapshots,owner frame/GPR/RET,{negatives} negatives; 3 callees modeled,REP retained,DF0')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('executable','algorithm','values'):p.add_argument(name,type=Path)
    a=p.parse_args();check(a.executable.read_bytes(),a.algorithm.read_bytes(),a.values.read_bytes())
