"""Execute genuine private CALL/RET for both remaining viewport values."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack_into
import sys

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
                               UC_X86_REG_EIP, UC_X86_REG_EFLAGS)
from capstone import Cs,CS_ARCH_X86,CS_MODE_32
from verify_c_leaf import TARGET_SHA256,verify_leaf_relocations
from le_fixups import read_le_fixups
from bind_viewport_case_values import MODEL,SECTIONS,verify_context,bind_section
MACHINE=Cs(CS_ARCH_X86,CS_MODE_32);MACHINE.detail=True
RAW_BIAS=0x25600
def checksum(blob):return sha256(blob).hexdigest()

CALL,ENTRY,RET=0x2c9cc,0x44796,0x2c9d1
SP=0x3ff200
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
      UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
VALUES=(0,1,479,767,0x7fffffff,0x80000000,0xffc2004d,0xffffffff)
FLAGS=(0x202,0x246,0x8d7,0xe13)


def replay(code,site,pinned_call,base,flags):
    uc=Uc(UC_ARCH_X86,UC_MODE_32)
    for page in (CALL&~0xfff,ENTRY&~0xfff,SP&~0xfff):
        uc.mem_map(page,0x1000)
    uc.mem_write(CALL,pinned_call)
    uc.mem_write(ENTRY-site,code)
    frame=bytearray((i*37+71)&255 for i in range(64))
    uc.mem_write(SP-16,bytes(frame))
    values=(0x8f15b2a0,base,0x9eba6c2d,0x7f514b08,0x4ecbe1a6,
            0x5cb80176,0xa7d82c1e,SP,flags)
    for r,v in zip(REGS,values):
        uc.reg_write(r,v)
    expected=[uc.reg_read(r) for r in REGS]
    preserve_mask=0xffffffff
    if site==0:
        expected[3]=0
        expected[8]=expected[8]&~0x8d5|0x44
        preserve_mask&=~0x10
    else:
        expected[2]=base
    observations=[]
    uc.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,
                lambda u,kind,address,size,val,extra:observations.append((kind,address,size)))
    uc.emu_start(CALL,RET,count=5)
    assert uc.reg_read(UC_X86_REG_EIP)==RET
    actual=[uc.reg_read(r) for r in REGS]
    assert actual[:8]==expected[:8] and actual[8]&preserve_mask==expected[8]&preserve_mask
    assert observations==[(UC_MEM_WRITE,SP-4,4),(UC_MEM_READ,SP-4,4)]
    pack_into('<I',frame,12,RET)
    assert bytes(uc.mem_read(SP-16,len(frame)))==frame



def main(exe,obj_path):
    reference=exe.read_bytes();assert checksum(reference)==TARGET_SHA256
    obj=obj_path.read_bytes();code,fields=verify_context(obj);assert fields==()
    pointers=read_le_fixups(reference)['pointers']
    for name,a,b,address in SECTIONS:
        body,refs=bind_section(obj,name,address,{})
        assert body==reference[address+RAW_BIAS:address+RAW_BIAS+b-a]
        verify_leaf_relocations(body,refs,pointers,address,code_bindings={})
    pinned_call=reference[RAW_BIAS+CALL:RAW_BIAS+RET]
    ins,=MACHINE.disasm(pinned_call,CALL)
    assert ins.mnemonic=='call' and ins.operands[0].imm==ENTRY
    assert code==bytes.fromhex('31d2c389d9c3')
    count=0
    for site in (0,3):
        for base in VALUES:
            for flags in FLAGS:
                replay(code,site,pinned_call,base,flags);count+=1
    assert count==64
    print('PASS:12 exact C case bytes;64 guarded native scalar CALL/RET cases;top-zero/full-height bottom register roles,all defined flags and caller stack;no gameplay bodies')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
