"""Exercise final board-state spans with an independent ordered-access model."""
from struct import pack
import board_final_state_model as model
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_WRITE
from unicorn.x86_const import *

BASE=0x28503;BODY_END=0x28706;END=0x28710;DATA=0x80000;STACK=0x3ff000;STOP=0x10000
SAVED=(UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
SAVE_VALUES=tuple(0x10203040+i*0x1010101 for i in range(6))
RETURNS={model.INIT_CRUSH:0x2850f,model.ACTIVATE_CRUSH:0x2851d,model.FINALIZE:0x286ea}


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
 cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,access)
 for pc in (*RETURNS,BODY_END,STOP):
  cpu.hook_add(UC_HOOK_CODE,instruction,begin=pc,end=pc)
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


REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)


def append_cases(code):
    count=0
    for index in (0,8191):
        for old in (0,2,63):
            for seed in (1,0x7fff0001,0x80000001,0xffff0001):
                cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(0x10000,code)
                memory=bytearray(b'\xa5'*model.DATA_SIZE);memory[model.WALL_COUNT:model.WALL_COUNT+2]=pack('<h',old);cpu.mem_write(DATA,bytes(memory))
                memory[model.WALL_COUNT:model.WALL_COUNT+2]=pack('<h',old+1);memory[model.WALL_LIST+old*2:model.WALL_LIST+old*2+2]=pack('<h',index)
                state=(seed,index,0x22334455,0x33445566,0x44556677,0x55667788,0x66778899,STACK)
                for reg,value in zip(REGS,state):cpu.reg_write(reg,value)
                flags=0xad6 if index==0 else 0xad7;cpu.reg_write(UC_X86_REG_EFLAGS,flags);cpu.emu_start(0x10000,0x10000+24,count=6)
                before=(seed&0xffff0000)|old;value=(before+1)&0xffffffff
                expected=(value,index,state[2],old,*state[4:])
                assert tuple(cpu.reg_read(r) for r in REGS)==expected
                assert cpu.mem_read(DATA,len(memory))==memory
                wanted=(flags&1)|(4 if (value&255).bit_count()%2==0 else 0)|(16 if (before&15)==15 else 0)|(64 if value==0 else 0)|(128 if value&0x80000000 else 0)|(2048 if before==0x7fffffff else 0)
                assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==wanted
                count+=1
    return count


def height_cases(code):
    count=0
    for index in (0,4095):
        for hindex,height in enumerate((-32768,-1,0,1,32767)):
            for rindex,repeat in enumerate((0,1,127,255)):
                tile=4095 if (hindex+rindex)%2 else 0;z=(0,1,0x7fffffff,0x80000000,0xffffffff)[(hindex+rindex)%5];cstat=0xffff if rindex%2 else 0
                cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(0x28588,code);memory=bytearray(b'\xa5'*model.DATA_SIZE)
                at=model.SPRITE+index*44
                for offset,n,value in ((8,4,z),(12,2,cstat),(14,2,tile),(21,1,repeat)):
                    memory[at+offset:at+offset+n]=value.to_bytes(n,'little')
                memory[model.HEIGHTS+tile*2:model.HEIGHTS+tile*2+2]=pack('<h',height);cpu.mem_write(DATA,bytes(memory))
                delta=(height*repeat*2)&0xffffffff;new_z=(z-delta)&0xffffffff;status=((delta&0xffff0000)|cstat)|0x181
                memory[at+8:at+12]=pack('<I',new_z);memory[at+12:at+14]=pack('<H',status&0xffff)
                state=(index*44,0x11223344,0x22334455,0x33445566,0x44556677,0x55667788,0x66778899,STACK)
                for reg,value in zip(REGS,state):cpu.reg_write(reg,value)
                cpu.reg_write(UC_X86_REG_EFLAGS,0xad7);cpu.emu_start(0x28588,0x285c6,count=20)
                assert tuple(cpu.reg_read(r) for r in REGS)==(state[0],new_z,state[2],status,*state[4:])
                assert cpu.mem_read(DATA,len(memory))==memory
                wanted=(128 if status&0x80000000 else 0)|(4 if (status&255).bit_count()%2==0 else 0)
                assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8c5==wanted
                count+=1
    return count


def check(memory, reject):
    native = memory[BASE:END]
    for case in (model.fixture(), boundary_case(0), boundary_case(-1), boundary_case(8192, True)):
        exercise(native, *case)
    for kwargs in (dict(cleanup=4), dict(clobber_final=True), dict(clobber_activation=True),
                   dict(force_df=True)):
        reject(exercise, native, *model.fixture(), **kwargs)
    wrong = bytearray(native)
    wrong[0x1ec + 1] = 0x1d
    reject(exercise, bytes(wrong), *model.fixture())

    # Probe the count and append operations with the index already live.
    append = memory[0x2853d:0x28543] + memory[0x28547:0x28559]
    height = native[0x85:0xc3]
    assert append_cases(append)
    assert height_cases(height)
    reject(append_cases, append[:8] + b'\xd3' + append[9:])
    reject(height_cases, height[:0x2c] + b'\x90' + height[0x2d:])
