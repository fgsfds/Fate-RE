"""Guarded scalar replay for the jump/duck private calls and placed flags."""
from struct import pack_into,pack
from pathlib import Path
from hashlib import sha256
import argparse
from le_fixups import read_le_fixups
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
import bind_player_vertical_input_fields as binder

from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
                               UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,
                               UC_X86_REG_EFLAGS,UC_X86_REG_EIP)
BASE,STOP,STACK=0x10000,0x10100,0x20000
CLOCK,VELOCITY=0x770b8,0x62f4c
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
      UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
VALUES=(0,1,0x007f8000,0x7fffffff,0x80000000,0xffffffff)
FLAGS=(0x202,0x246,0x8d7)
ARITH=0x8d5
ENTRIES={'player':0,'dx':4,'dx_eax':8,'running':0xc,'velocity':0x17,'velocity_sub':0x1e,
         'velocity_store':0x25,'velocity_lea':0x2c,'input':0x33,'ax':0x38,'clock':0x3a,
         'deadline':0x41,'running_test':0xc,'deadline_cmp':0x41}


def signed(x,bits=32):
    return x if x < 1<<(bits-1) else x-(1<<bits)


def test_flags(value,flags):
    return ((flags&~ARITH)|(4 if (value&255).bit_count()%2==0 else 0)|
            (0x40 if value==0 else 0)|(0x80 if value>>31 else 0))


def subtract_flags(x,y,flags):
    result=(x-y)&0xffffffff
    return (test_flags(result,flags)|int(x<y)|((x^y^result)&0x10)|
            (0x800 if (x^y)&(x^result)&0x80000000 else 0))


def run(code,op,index,x,y,flags,fragment=None):
    slot=index*4
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    for page in (BASE,STACK,CLOCK&~0xfff,VELOCITY&~0xfff):
        cpu.mem_map(page,0x1000)
    cpu.mem_write(BASE,code)
    memory={}
    for addr,value in ((CLOCK,x),(VELOCITY+slot,x)):
        guard=bytearray(range(32))
        pack_into('<I',guard,12,value)
        memory[addr]=guard
        cpu.mem_write(addr-12,bytes(guard))
    sp=STACK+0x100
    frame=bytearray(range(0x48))
    pack_into('<I',frame,0x10,STOP-4 if op=='input' else STOP)
    pack_into('<I',frame,0x28,x)
    cpu.mem_write(sp-0x10,bytes(frame))
    ebp=y if op in ('deadline','deadline_cmp','velocity_store') else x if op in ('velocity_sub','velocity_lea') else 0x8a3917b5
    eax=slot if op in ('velocity','velocity_store') else x if op in ('running','running_test','ax') else 0xb9813502
    regs=(eax,x if op in ('deadline','deadline_cmp') else 0xa315907c,0x9a158bfe,
          x if op in ('dx','dx_eax') else 0x6abc8023,x if op=='player' else 0x2a157ac3,0xe820ac64,ebp,sp,flags)
    for register,value in zip(REGS,regs):
        cpu.reg_write(register,value)
    expected=[cpu.reg_read(register) for register in REGS]
    entry=ENTRIES[op];start=BASE+entry;stop=STOP
    if fragment is not None:
        cpu.mem_write(BASE+entry,bytes(fragment));stop=BASE+entry+len(fragment)
    undefined_flags=0
    if op in ('running_test','deadline_cmp'):
        stop=BASE+ENTRIES[op]+2
        if op=='running_test':
            expected[8]=test_flags(x,expected[8])
            undefined_flags=0x10
        else:
            expected[8]=subtract_flags(x,y,expected[8])
    else:
        expected[7]=sp if fragment is not None else sp+(28 if op=='input' else 4)
        if op in ('player','dx','dx_eax','ax'):
            expected[3 if op=='dx' else 0]=signed(x&0xffff,16)&0xffffffff
        elif op in ('running','deadline'):
            result=int(x!=0 if op=='running' else signed(x)>signed(y))
            expected[0]=result
            expected[8]=test_flags(result,expected[8])
            undefined_flags=0x10
        elif op in ('velocity','clock'):
            expected[6]=x
        elif op=='velocity_sub':
            expected[6]=(x-0xc0)&0xffffffff
            expected[8]=subtract_flags(x,0xc0,expected[8])
        elif op=='velocity_store':
            pack_into('<I',memory[VELOCITY+slot],12,ebp)
        elif op=='velocity_lea':
            expected[3]=(x-0xc0)&0xffffffff
        elif op=='input':
            expected[0]=x
    if fragment is None and op not in ('running_test','deadline_cmp'):
        caller=STOP-(9 if op=='input' else 5)
        cleanup=b'\x8d\x64\x24\x18' if op=='input' else b''
        cpu.mem_write(caller,b'\xe8'+pack('<i',BASE+entry-(caller+5))+cleanup)
        cpu.reg_write(UC_X86_REG_ESP,sp+4);start=caller
    cpu.emu_start(start,stop,count=16)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    after=[cpu.reg_read(register) for register in REGS]
    assert after[:8]==expected[:8] and (after[8]&~undefined_flags)==(expected[8]&~undefined_flags)
    assert bytes(cpu.mem_read(sp-0x10,len(frame)))==frame
    assert all(bytes(cpu.mem_read(at-12,len(guard)))==guard for at,guard in memory.items())



def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    owner=ref[0x509ed:0x51a3d];assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    blob=(build/'pvinput.obj').read_bytes();binder.verify_context(blob)
    pointers=read_le_fixups(ref)['pointers'];mixed=bytearray(owner);slices=[];total=data=0
    op_for={0:'player',4:'dx',8:'dx_eax',0xc:'running_test',0x17:'velocity',
            0x1e:'velocity_sub',0x25:'velocity_store',0x2c:'velocity_lea',0x33:'input',
            0x38:'ax',0x3a:'clock',0x41:'deadline_cmp'}
    for name,a,b,address in binder.SECTIONS:
        code,fields=binder.bind_section(blob,name,address,{})
        at=address-0x2b3ed;before=owner[at:at+len(code)];assert before==code
        verify_leaf_relocations(code,fields,pointers,address,code_bindings={})
        mixed[at:at+len(code)]=code;total+=len(code);data+=len(fields)
        slices.append((op_for[a],before,code))
    assert (len(slices),total,data)==(16,59,3) and mixed==owner
    code=bytearray(72)
    for n,(_,at,name) in enumerate(binder.MODEL['publics']):
        body,_=bind_leaf_details(blob,name,binder.DATA,address=BASE+at,functions={})
        end=binder.MODEL['publics'][n+1][1] if n+1<len(binder.PUBLICS) else 72
        assert len(body)==end-at;code[at:end]=body
    count=pairs=0
    for op in ENTRIES:
      for slot in (0,15):
       for x in VALUES:
        for y in VALUES if op in ('deadline','deadline_cmp') else (0x13579bdf,):
         for flags in FLAGS:
            run(bytes(code),op,slot,x,y,flags);count+=1
    for op,before,after in slices:
      for slot in (0,15):
       for x in VALUES:
        for y in VALUES if op=='deadline_cmp' else (0x13579bdf,):
         for flags in FLAGS:
            run(bytes(code),op,slot,x,y,flags,before)
            run(bytes(code),op,slot,x,y,flags,after);pairs+=1
    mutations=((5,0xb7,'dx',0xffffffff,1),(0x38,0x90,'ax',0x8000,1),
               (0x36,0x14,'input',0xffffffff,1),(0x2e,0x41,'velocity_lea',0,1),
               (0x20,0xc1,'velocity_sub',0,1),(0xf,0x94,'running',0,1),
               (0x41,0x3b,'deadline_cmp',1,0))
    for at,value,op,x,y in mutations:
        bad=bytearray(code);bad[at]=value
        try:run(bytes(bad),op,15,x,y,0x8d7)
        except AssertionError:pass
        else:raise AssertionError('Vertical input oracle accepted mutation')
    assert (count,pairs)==(864,756)
    print('PASS:59 C bytes,3 DATA,16 placements;864 private/flag/frame cases with real CALL/24B cleanup;756 original/placed scalar pairs;7 mutations;upper-register poison and all reused operations checked')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('build',type=Path)
    a=p.parse_args();main(a.exe,a.build)
