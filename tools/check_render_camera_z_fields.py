"""Replay prior-Z C accessors with real calls and exact owner instructions."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EIP,UC_X86_REG_EFLAGS
from bind_render_camera_z_fields import DATA,SECTIONS,verify_context,bind_section
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from le_fixups import read_le_fixups
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_EFLAGS)
START,CALLER,SP=0x310000,0x310100,0x3ff400
VALUES=(0,1,0xffffffff,0x80000000,0x7fffffff,0x12345678)
def replay(code,inputs,index,value,native):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0x1000,0x320000);cpu.mem_map(0x3ff000,0x1000)
    cpu.mem_write(START,code);cpu.mem_write(CALLER,b'\xe8'+pack('<i',START-CALLER-5))
    memory=DATA['_previous_z']+4*index
    guard=bytearray(range(12));guard[4:8]=pack('<I',value);cpu.mem_write(memory-4,bytes(guard))
    stack=bytearray((i*31+17)&255 for i in range(0x1000));cpu.mem_write(0x3ff000,bytes(stack))
    for reg,num in zip(REGS,inputs):cpu.reg_write(reg,num)
    cpu.reg_write(UC_X86_REG_ESP,SP)
    cpu.emu_start(CALLER if native else START,CALLER+5 if native else START+len(code),count=10)
    assert cpu.reg_read(UC_X86_REG_ESP)==SP
    assert bytes(cpu.mem_read(memory-4,12))==guard
    if native:stack[SP-4-0x3ff000:SP-0x3ff000]=pack('<I',CALLER+5)
    assert bytes(cpu.mem_read(0x3ff000,0x1000))==stack
    return tuple(cpu.reg_read(r) for r in REGS)
def main(exe_path,obj_path):
    exe=exe_path.read_bytes();assert sha256(exe).hexdigest()==TARGET_SHA256
    obj=obj_path.read_bytes();verify_context(obj);pointers=read_le_fixups(exe)['pointers']
    count=0
    for name,a,b,at in SECTIONS:
        body,fields=bind_section(obj,name,at,{})
        assert body==exe[at+0x25600:at+0x25600+b-a]
        verify_leaf_relocations(body,fields,pointers,at,code_bindings={})
        getter=name=='camera_prior_z_read'
        public='camera_prior_z_' if getter else 'camera_z_delta_'
        private,_=bind_leaf_details(obj,public,DATA,address=START,functions={})
        assert private==body+b'\xc3'
        cases=((index,0x965abcd0,value) for index in range(16) for value in VALUES) if getter else ((3,current,prior) for current in VALUES for prior in VALUES)
        for index,current,prior in cases:
            inputs=(current,0xa13b579d,0xcee05a91,0x7ff12345,index,0x98abcdef,prior,0xed7)
            expected=list(inputs);expected[6 if getter else 0]=prior if getter else (current-prior)&0xffffffff
            original=replay(body,inputs,index,prior,False);native=replay(private,inputs,index,prior,True)
            assert original==native
            assert original[:7]==tuple(expected[:7])
            if getter:assert original[7]==inputs[7]
            count+=1
    assert count==132
    print('PASS:9 prior-Z C bytes/one LE;132 scalar/original/private CALL cases;EBP output/live read,wrap,all GPRs/flags,stack and DATA guards')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('obj',type=Path)
    a=p.parse_args();main(a.exe,a.obj)
