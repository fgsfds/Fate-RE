"""Synthetic normal CALL ABI and exact placed-CMP EFLAGS checks."""
from struct import pack_into,pack
from pathlib import Path
from hashlib import sha256
import argparse
from le_fixups import read_le_fixups
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
import bind_player_vertical_target_fields as binder

from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
                               UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,
                               UC_X86_REG_EFLAGS,UC_X86_REG_EIP)
BASE,STOP,STACK=0x10000,0x10100,0x20000
CLOCK,DEADLINE,Z,VELOCITY=0x770b8,0x62edc,0x5ad1c,0x62f4c
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
      UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
VALUES=(0,1,0x7fffffff,0x80000000,0xfffffff0,0xffffffff)
FLAGS=(0x202,0x246,0x8d7)
ARITH=0x8d5


def signed(x):
    return x if x<0x80000000 else x-0x100000000


def arithmetic(x,y,flags,subtract):
    wide=x-y if subtract else x+y
    result=wide&0xffffffff
    overflow=((x^y) if subtract else ~(x^y))&(x^result)&0x80000000
    cf=wide<0 if subtract else wide>0xffffffff
    pf=(result&255).bit_count()%2==0
    return ((flags&~ARITH)|int(cf)|(4 if pf else 0)|((x^y^result)&0x10)|
            (0x40 if not result else 0)|(0x80 if result>>31 else 0)|(0x800 if overflow else 0))


def run(code,op,index,x,y,flags,fragment=None):
    zdiv=index*4
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    for page in (BASE,STACK,CLOCK&~0xfff,DEADLINE&~0xfff,Z&~0xfff):
        cpu.mem_map(page,0x1000)
    cpu.mem_write(BASE,code)
    memory={}
    for address,value in ((CLOCK,x),(DEADLINE+zdiv,y),(Z+zdiv,y),(VELOCITY+zdiv,x)):
        guard=bytearray(range(32))
        pack_into('<I',guard,12,value)
        memory[address]=guard
        cpu.mem_write(address-12,bytes(guard))
    sp=STACK+0x100
    frame=bytearray(range(0x40))
    pack_into('<I',frame,0x10,STOP)
    cpu.mem_write(sp-0x10,bytes(frame))
    before=(0xb9813502,x,0x9a158bfe,zdiv,0x2a157ac3,x,
            x if op in ('deadline','deadline_cmp') else y,sp,flags)
    for register,value in zip(REGS,before):
        cpu.reg_write(register,value)
    expected=[cpu.reg_read(register) for register in REGS]
    entry={'clock':0,'deadline':7,'deadline_cmp':7,'z':0x16,'above':0x1d,
           'above_cmp':0x1d,'add':0x24,'delta':0x2c}[op]
    stop=STOP
    start=BASE+entry
    if fragment is not None:
        cpu.mem_write(BASE+entry,bytes(fragment));stop=BASE+entry+len(fragment)
    undefined_flags=0
    if op.endswith('_cmp'):
        stop=BASE+entry+(6 if op=='deadline_cmp' else 2)
        expected[8]=arithmetic(x,y,expected[8],True)
    else:
        expected[7]=sp if fragment is not None else sp+4
        if op=='clock':
            expected[6]=x
        elif op=='z':
            expected[6]=y
        elif op in ('deadline','above'):
            result=int(signed(x)<signed(y) if op=='deadline' else signed(x)>signed(y))
            expected[0]=result
            expected[8]=(expected[8]&~ARITH)|(0x44 if not result else 0)
            undefined_flags=0x10
        elif op=='add':
            pack_into('<I',memory[VELOCITY+zdiv],12,(x+0x60)&0xffffffff)
            expected[8]=arithmetic(x,0x60,expected[8],False)
        elif op=='delta':
            expected[1]=(x-y)&0xffffffff
            expected[8]=arithmetic(x,y,expected[8],True)
    if fragment is None and not op.endswith('_cmp'):
        caller=STOP-5
        cpu.mem_write(caller,b'\xe8'+pack('<i',BASE+entry-STOP))
        cpu.reg_write(UC_X86_REG_ESP,sp+4);start=caller
    cpu.emu_start(start,stop,count=16)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    after=[cpu.reg_read(register) for register in REGS]
    assert after[:8]==expected[:8] and (after[8]&~undefined_flags)==(expected[8]&~undefined_flags)
    assert bytes(cpu.mem_read(sp-0x10,len(frame)))==frame
    assert all(bytes(cpu.mem_read(at-12,len(g)))==g for at,g in memory.items())



def main(exe,build):
    reference=exe.read_bytes();assert sha256(reference).hexdigest()==TARGET_SHA256
    owner=reference[0x509ed:0x51a3d];assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    blob=(build/'pvtarg.obj').read_bytes();binder.verify_context(blob)
    pointers=read_le_fixups(reference)['pointers'];mixed=bytearray(owner);original={};placed={};total=data=0
    ops=('clock','deadline_cmp','z','above_cmp','add','delta')
    for (symbol,a,b,address),op in zip(binder.SECTIONS,ops):
        body,fields=binder.bind_section(blob,symbol,address,{})
        at=address-0x2b3ed;original[op]=owner[at:at+len(body)];placed[op]=body
        assert body==original[op]
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
        mixed[at:at+len(body)]=body;total+=len(body);data+=len(fields)
    assert (total,data)==(29,4) and mixed==owner
    private=bytearray(47)
    for n,(_,at,name) in enumerate(binder.MODEL['publics']):
        code,fields=bind_leaf_details(blob,name,binder.DATA,address=BASE+at,functions={})
        end=binder.MODEL['publics'][n+1][1] if n+1<len(binder.PUBLICS) else 47
        assert len(code)==end-at
        private[at:end]=code
    assert private[0xd:0x16].hex()=='0f9cc025ff000000c3'
    assert private[0x1f:0x24].hex()=='0f9fc0ebec'
    count=pairs=0
    for op in ('clock','deadline','z','above','add','delta','deadline_cmp','above_cmp'):
      for index in (0,15):
       for x in VALUES:
        for flags in FLAGS:
         for y in VALUES if op in ('deadline','above','delta','deadline_cmp','above_cmp') else (0x1234abcd,):
            run(bytes(private),op,index,x,y,flags);count+=1
            if op in original:
                run(bytes(private),op,index,x,y,flags,original[op])
                run(bytes(private),op,index,x,y,flags,placed[op]);pairs+=1
    mutations=((0xe,0x9e,'deadline',0,0),(0x20,0x9d,'above',0,0),
               (0x11,0,'deadline',0,1),(0x2a,0x61,'add',0xffffffff,1),
               (0x2c,0x01,'delta',1,1),(7,0x39,'deadline_cmp',1,0))
    for at,value,op,x,y in mutations:
        bad=bytearray(private);bad[at]=value
        try:run(bytes(bad),op,15,x,y,0x8d7)
        except AssertionError:pass
        else:raise AssertionError('Vertical target oracle accepted semantic mutation')
    assert (count,pairs)==(1188,756)
    print('PASS:29 C bytes,4 DATA;1188 guarded scalar/private CALL/CMP cases;756 original/placed scalar pairs;6 mutations;Boolean AND flags separate from owner CMP flags;valid player offsets, dword wrap and frame guards')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('build',type=Path)
    a=p.parse_args();main(a.exe,a.build)
