"""Scalar word-mask and repeated sprite-index preparation, including real C calls."""
import argparse
from pathlib import Path
from hashlib import sha256
from struct import pack,unpack
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE
from unicorn.x86_const import *
import verify_c_leaf
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from le_fixups import read_le_fixups
import bind_held_buttons as fields

DS,STACK,PRIVATE,CALLER=0x80000,0x3ff000,0x380000,0x37ff00
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
      UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)

def logical_flags(value):
    return (4 if (value&255).bit_count()%2==0 else 0)|(64 if value==0 else 0)|(value&128)

def execute(code,start,seed,memory,expected,reads,flags,mask,*,call=False):
    u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(0,0x400000);u.mem_write(start,code)
    for address,data in memory:u.mem_write(address,data)
    frame=bytes((i*59+13)&255 for i in range(128));u.mem_write(STACK-64,frame)
    for r,value in seed.items():u.reg_write(r,value)
    u.reg_write(UC_X86_REG_ESP,STACK);u.reg_write(UC_X86_REG_EFLAGS,0xad7)
    observed_reads=[];writes=[]
    u.hook_add(UC_HOOK_MEM_READ,lambda _u,_a,address,width,_v,_d:observed_reads.append((address,width)))
    u.hook_add(UC_HOOK_MEM_WRITE,lambda _u,_a,address,width,value,_d:writes.append((address,width,value&((1<<(8*width))-1))))
    wanted_frame=bytearray(frame);wanted_writes=[];wanted_reads=list(reads)
    if call:
        u.mem_write(CALLER,b"\xe8"+pack('<i',start-CALLER-5))
        u.emu_start(CALLER,CALLER+5,count=40);stop=CALLER+5
        wanted_writes=[(STACK-4,4,stop)];wanted_reads.append((STACK-4,4))
        wanted_frame[60:64]=pack('<I',stop)
    else:
        u.emu_start(start,start+len(code),count=40);stop=start+len(code)
    assert u.reg_read(UC_X86_REG_EIP)==stop and u.reg_read(UC_X86_REG_ESP)==STACK
    assert {r:u.reg_read(r) for r in REGS}==expected
    assert u.reg_read(UC_X86_REG_EFLAGS)&mask==flags
    assert observed_reads==wanted_reads and writes==wanted_writes
    assert bytes(u.mem_read(STACK-64,128))==wanted_frame
    for address,data in memory:assert bytes(u.mem_read(address,len(data)))==data

def main(exe,build):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    reference=exe.read_bytes();assert sha256(reference).hexdigest()==TARGET_SHA256
    blob=(build/'heldbtn.obj').read_bytes();fields.verify_context(blob)
    pointers=read_le_fixups(reference)['pointers'];cases=0
    for symbol,a,b,address in fields.SECTIONS:
        body,refs=fields.bind_section(blob,symbol,address,{})
        original=bytearray(reference[address+0x25600:address+0x25600+len(body)])
        assert body==original
        verify_leaf_relocations(body,refs,pointers,address,code_bindings={})
        runtime=bytearray(body)
        for at,target in refs.items():
            original[at:at+4]=pack('<I',int.from_bytes(original[at:at+4],'little')+DS)
            runtime[at:at+4]=pack('<I',target+DS)
        assert original==runtime
        seed={r:0x17283940+i*0x112233 for i,r in enumerate(REGS)}
        if 'button_value' in symbol:
            mask_value=1 if 'left' in symbol else 2
            public='held_left_button_' if mask_value==1 else 'held_right_button_'
            full,_=bind_leaf_details(blob,public,{name:value+DS for name,value in fields.DATA.items()},address=PRIVATE)
            for high in (0,0x100,0x8000,0xff00):
              for low in range(256):
                value=high|low;result=value&mask_value
                expected=dict(seed);expected[UC_X86_REG_EAX]=result
                memory=[(DS+0x7dee2,pack('<H',value))]
                for code,start,call in ((bytes(original),address,False),(bytes(runtime),address,False),
                                        (bytes(runtime),PRIVATE,False),(full,PRIVATE,True)):
                    execute(code,start,seed,memory,expected,[(DS+0x7dee2,2)],logical_flags(result),0x8c5,call=call)
                cases+=1
        else:
            for slot in (-32768,-1,0,1,3,11,127,1024,2048,4095):
                expected=dict(seed);expected[UC_X86_REG_EAX]=(44*slot)&0xffffffff
                memory=[(DS+0x2bf8,pack('<h',slot))]
                for code,start in ((bytes(original),address),(bytes(runtime),address),(bytes(runtime),PRIVATE)):
                    execute(code,start,seed,memory,expected,[(DS+0x2bf8,2)],0,0x801)
                cases+=1
    full,_=bind_leaf_details(blob,'held_centered_flag_',
        {name:value+DS for name,value in fields.DATA.items()},address=PRIVATE)
    for slot in (0,1,3,11,127,1024,2048,4095):
      for cstat in (0,1,127,128,255,0x8000,0xff7f,0xffff):
        value=cstat&128;expected=dict(seed)
        expected[UC_X86_REG_EAX]=(44*slot&0xffff0000)|value;expected[UC_X86_REG_EDX]=value
        record=DS+0x2040a0+44*slot+12
        execute(full,PRIVATE,seed,[(DS+0x2bf8,pack('<h',slot)),(record,pack('<H',cstat))],
                expected,[(DS+0x2bf8,2),(record,2)],logical_flags(value),0x8c5,call=True)
        cases+=1
    assert cases==2172
    print('PASS:82 C bytes,eight DATA LE sites; 2048 word-mask cases/four streams,'
          '60 index-prefix cases/three streams(including negative arithmetic only),64 valid private flag calls; exact read widths,GPRs,'
          'defined byte-AND/IMUL flags,readonly data,stack guards and actual CALL/RET')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('build',type=Path)
    a=p.parse_args();main(a.exe,a.build)
