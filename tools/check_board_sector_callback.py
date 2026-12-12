"""Verify the shared board sector callback, initial test entry and signed JG."""
from struct import pack
from capstone import Cs,CS_ARCH_X86,CS_MODE_32
from capstone.x86_const import X86_OP_IMM
from check_fwrite_advance import subtraction_flags
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_WRITE
from unicorn.x86_const import *

BASE=0x284c8;END=0x28503;DATA=0x80000;STACK=0x3ff000;PAN=0x11f94;AGAIN=0x27e42
regs=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
sector=DATA+0x27c3a0;count_at=DATA+0x289154


def incoming_edges(code):
    dis=Cs(CS_ARCH_X86,CS_MODE_32);dis.detail=True;edges={BASE:set(),0x284f0:set()}
    for insn in dis.disasm(code,0x27a8c):
        if insn.mnemonic.startswith('j') and insn.operands[0].type==X86_OP_IMM:
            target=insn.operands[0].imm
            if target in edges:edges[target].add(insn.address)
    assert len(edges[BASE])==14 and edges[0x284f0]=={0x27e3d},'Shared sector entry edges differ'


def exercise(code,index,tag,count,test_only=False,cleanup=0,clobber=False):
 cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(BASE,code);cpu.mem_write(PAN,b'\xc3' if cleanup==0 else b'\xc2'+pack('<H',cleanup))
 initial=(0xabcddcba,0x12345678,0x23456789,0x3456789a,0x456789ab,0x56789abc,0x6789abcd)
 for reg,value in zip(regs,initial):cpu.reg_write(reg,value)
 cpu.reg_write(UC_X86_REG_ESP,STACK);cpu.reg_write(UC_X86_REG_EFLAGS,0xad7);cpu.mem_write(STACK-32,b'\x93'*96);cpu.mem_write(STACK+4,pack('<i',index))
 data=bytearray(bytes(range(1,251))*(40960//250+1));data=data[:40960]
 if index<1024:data[index*40+34:index*40+36]=pack('<h',tag)
 cpu.mem_write(sector-8,b'leftleft'+bytes(data)+b'edgeedge');cpu.mem_write(count_at-8,b'leftleft'+pack('<h',count)+b'edgeedge')
 events=[];called=not test_only and 18<=tag<=29
 expected=[]
 if not test_only:
  expected=[('r',STACK+4,4,index),('r',sector+index*40+34,2,tag&0xffff)]
  if called:expected.append(('call',PAN))
  expected.extend((('r',STACK+4,4,index),('w',STACK+4,4,index+1)))
 final=index if test_only else index+1
 expected.extend((('r',STACK+4,4,final),('r',count_at,2,count&0xffff)))
 def memory(machine,kind,address,size,value,_):
  if address==STACK+4 or sector<=address<sector+40960 or address==count_at:
   if kind!=UC_MEM_WRITE:value=int.from_bytes(machine.mem_read(address,size),'little')
   events.append(('w' if kind==UC_MEM_WRITE else 'r',address,size,value))
 def code_hook(machine,address,_size,_):
  if address==PAN:
   assert machine.reg_read(UC_X86_REG_ESP)==STACK-4 and machine.mem_read(STACK-4,4)==pack('<I',0x284ec)
   assert machine.reg_read(UC_X86_REG_EAX)==index and machine.reg_read(UC_X86_REG_EDX)==index
   events.append(('call',PAN))
   if clobber:machine.reg_write(UC_X86_REG_EBX,0)
   machine.reg_write(UC_X86_REG_EAX,0xdeadbeef);machine.reg_write(UC_X86_REG_EFLAGS,0xad7)
  if address in (AGAIN,END):machine.emu_stop()
 cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,memory);cpu.hook_add(UC_HOOK_CODE,code_hook)
 cpu.emu_start(0x284f0 if test_only else BASE,0,count=100)
 assert events==expected,(index,tag,count,test_only,events,expected)
 assert cpu.reg_read(UC_X86_REG_EIP)==(AGAIN if count>final else END)
 assert tuple(cpu.reg_read(r) for r in regs)==(count&0xffffffff,initial[1],initial[2],final,*initial[4:])
 assert cpu.reg_read(UC_X86_REG_ESP)==STACK and cpu.mem_read(STACK,28)==b'\x93'*4+pack('<I',final)+b'\x93'*20
 assert cpu.mem_read(STACK-32,32)==b'\x93'*28+(pack('<I',0x284ec) if called else b'\x93'*4)
 assert cpu.mem_read(STACK+28,36)==b'\x93'*36
 assert cpu.mem_read(sector-8,len(data)+16)==b'leftleft'+data+b'edgeedge'
 assert cpu.mem_read(count_at-8,18)==b'leftleft'+pack('<h',count)+b'edgeedge'
 lhs=count&0xffffffff;rhs=final&0xffffffff
 assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==subtraction_flags(lhs,rhs,(lhs-rhs)&0xffffffff)


def check(memory, reject):
    code = memory[0x27a8c:0x28710]
    native = memory[BASE:END]
    incoming_edges(code)
    for count in (-32768, -1, 0, 1, 1024, 32767):
        for index in (0, 1, 1023):
            for tag in (-32768, -1, 0, 17, 18, 19, 28, 29, 30, 32767):
                exercise(native, index, tag, count)
        for index in (0, 1, 1024):
            exercise(native, index, 29, count, True)

    for kwargs in (dict(cleanup=4), dict(clobber=True)):
        reject(exercise, native, 0, 18, 1, **kwargs)
    for offset, value, args in ((0x34, 0xc2, (0, 18, 2, False)), (0x36, 0x87, (0, 29, -1, True)),
                                (0x16, 0x72, (0, -1, 1, False))):
        reject(exercise, native[:offset] + bytes([value]) + native[offset + 1:], *args)
    wrong = bytearray(code)
    wrong[0x27e73 - 0x27a8c + 2] ^= 1
    reject(incoming_edges, bytes(wrong))
