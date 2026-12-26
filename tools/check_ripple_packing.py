"""Check bounded signed ripple lane packing and its register ABI."""
import argparse,json
from pathlib import Path
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import *
from ripple_fixture import Ripple
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--exe',type=Path,required=True)
p.add_argument('--build',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
native=Ripple(a.exe.read_bytes(),a.build).loaded
cases=0
# Skip the pointer advances interleaved between each shift and its add.
for lane,code,partials in (
 (2,native[682:699]+native[702:704],(0,1,248,255,0xffffffff,0x80000001)),
 (3,native[742:750]+native[753:755],(0,1,31,0x1f00,0x1f1f,0x1234)),
 (4,native[793:808],(0,1,31,0x1f00,0x1f1f1f,0x123456))):
 cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x10000);cpu.mem_write(0x1000,code)
 for first in partials:
  for value in range(256):
   for upper in (0,0xffffff00,0x80000000,0x12345600):
    second=upper|value
    cpu.mem_write(0x8000,b'\xa5'*20)
    cpu.reg_write(UC_X86_REG_ESP,0x8000)
    cpu.reg_write(UC_X86_REG_EAX,second);cpu.reg_write(UC_X86_REG_EDI,first)
    regs=(UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EBP)
    for i,r in enumerate(regs):cpu.reg_write(r,0xabc00000+i)
    cpu.emu_start(0x1000,0x1000+len(code),count=30)
    assert cpu.reg_read(UC_X86_REG_EIP)==0x1000+len(code) and cpu.reg_read(UC_X86_REG_ESP)==0x8000
    assert cpu.mem_read(0x8000,20)==b'\xa5'*20
    if lane==2: eax=(value&248)<<5;edi=((first&248)>>3)+eax
    elif lane==3:eax=(value&248)<<13;edi=first+eax
    else:eax=(first+((value&248)<<21)-0x3d3d3d3e)&0xffffffff;edi=first
    assert cpu.reg_read(UC_X86_REG_EAX)==eax and cpu.reg_read(UC_X86_REG_EDI)==edi
    assert all(cpu.reg_read(r)==0xabc00000+i for i,r in enumerate(regs))
    cases+=1
result=dict(status='PASS',cases=cases,native_bytes=44)
a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
