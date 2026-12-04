"""Midpoint operation values, complete registers, flags and real frame suffix."""
from pathlib import Path
from hashlib import sha256
from struct import pack,pack_into
import argparse
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EIP
from check_player_entry import REG,FRAME,PRIVATE,CALLER,load
from check_player_entry_fields import add_flags
from check_start_hook import DS,image
from le_fixups import read_le_fixups,pointer_range
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
import bind_player_activation_fields as binder

VALUES=(0,1,0x7fffffff,0x80000000,0xfffffff0,0xffffffff)
FLAGS=(0x202,0x246,0x8d7)

def replay(memory,code,address,kind,x,y,flags,index,private=False):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,len(memory));cpu.mem_write(0,bytes(memory))
    cpu.mem_write(address,bytes(code));wall=DS+binder.DATA['_activation_midpoint_walls']+index*32
    record=bytearray(b'\xa5'*32);pack_into('<I',record,0,x);cpu.mem_write(wall,bytes(record))
    frame=bytearray(range(64));cpu.mem_write(FRAME,bytes(frame))
    regs=dict(eax=index*32,ebx=0xfb98e501,ecx=x,edx=y,esi=0x2a157ac3,edi=0xe820ac64,ebp=y,esp=FRAME,flags=flags)
    for n,v in regs.items():cpu.reg_write(REG[n],v)
    if private:
        cleanup=b'\x8d\x64\x24\x0c' if kind=='store' else b''
        cpu.mem_write(CALLER,b'\xe8'+pack('<i',address-(CALLER+5))+cleanup)
        cpu.reg_write(REG['esp'],FRAME+4);start,stop=CALLER,CALLER+5+len(cleanup)
    else:start,stop=address,address+len(code)
    cpu.emu_start(start,stop,count=24)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    expected=dict(regs)
    if kind=='read':expected['ebp']=x
    elif kind=='sum':expected.update(ecx=(x+y)&0xffffffff,flags=add_flags(x,y,flags))
    else:pack_into('<I',frame,12,x);pack_into('<I',frame,8,y)
    actual={n:cpu.reg_read(r) for n,r in REG.items()}
    assert actual['esp']==FRAME+(16 if kind=='store' else 4) if private else actual['esp']==FRAME
    actual['esp']=FRAME;assert actual==expected,(kind,x,y,actual,expected)
    assert bytes(cpu.mem_read(FRAME+(4 if private else 0),64-(4 if private else 0)))==bytes(frame[4:] if private else frame)
    assert bytes(cpu.mem_read(wall,32))==bytes(record)
    return actual,bytes(cpu.mem_read(FRAME+4,60))

def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    owner=ref[0x509ed:0x51a3d];assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    blob=(build/'pactfld.obj').read_bytes();binder.verify_context(blob)
    pointers=read_le_fixups(ref)['pointers'];memory=image(ref);total=data=cases=0
    for (symbol,a,b,address),kind in zip(binder.SECTIONS,('read','sum','store')):
        body,refs=binder.bind_section(blob,symbol,address,{})
        assert body==owner[address-0x2b3ed:address-0x2b3ed+len(body)]
        verify_leaf_relocations(body,refs,pointers,address,code_bindings={});total+=len(body);data+=len(refs)
        n=max(n for n,row in enumerate(binder.MODEL['publics']) if row[1]<=a);public=binder.PUBLICS[n]
        private,fields=bind_leaf_details(blob,public,binder.DATA,address=PRIVATE,functions={})
        private=load(private,{at:v+DS for at,v in fields.items()})
        assert len(private)==len(body)+1 and private[-1:]==b'\xc3'
        original=load(body,{at:v+DS for at,v in refs.items()})
        for x in VALUES:
          for flags in FLAGS:
            for y,index in ((0x1234abcd,i) for i in (0,1,255,4096,8191)) if kind=='read' else ((y,0) for y in VALUES):
                before=replay(memory,original,address,kind,x,y,flags,index)
                after=replay(memory,private,PRIVATE,kind,x,y,flags,index,True)
                assert before==after;cases+=1
    assert (total,data,cases)==(16,1,306)
    for n,(bad,kind) in enumerate(((b'\x29\xe9','sum'),(b'\x89\x4c\x24\x08\x89\x54\x24\x0c','store'))):
        try:replay(memory,bad,0x2c143 if kind=='sum' else 0x2c14c,kind,1,0x7fffffff,0x8d7,0)
        except AssertionError:pass
        else:raise AssertionError('Midpoint oracle accepted mutation '+str(n))
    print('PASS:16 midpoint C bytes,1 DATA;306 original/private full-register/flag/frame CALL pairs;2 semantic mutations;real12B suffix and outgoing arguments guarded')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('build',type=Path)
    a=p.parse_args();main(a.exe,a.build)
