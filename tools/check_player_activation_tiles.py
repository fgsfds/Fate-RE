"""Tile update widths, live byte offsets and complete machine CALL contracts."""
from pathlib import Path
from struct import pack,pack_into
from hashlib import sha256
import argparse
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EIP
from check_player_entry import REG,FRAME,PRIVATE,CALLER,load
from check_start_hook import DS,image
from le_fixups import read_le_fixups
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
import bind_player_activation_tiles as binder

def replay(memory,code,address,table,stride,field,tile,index,fill,flags,private=False):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,len(memory));cpu.mem_write(0,bytes(memory))
    cpu.mem_write(address,bytes(code));record=DS+table+stride*index
    data=bytearray(b'\x93'*16+bytes([fill])*stride+b'\x69'*16);cpu.mem_write(record-16,bytes(data))
    stack=b'\x67'*64;cpu.mem_write(FRAME,stack)
    regs=dict(eax=stride*index,ebx=0x9bac2461,ecx=0x7ab63957,edx=0xa5c90018,esi=0xa551000f,edi=0xdab10536,ebp=0x7fac1982,esp=FRAME,flags=flags)
    for n,v in regs.items():cpu.reg_write(REG[n],v)
    if private:
        cpu.mem_write(CALLER,b'\xe8'+pack('<i',address-(CALLER+5)))
        cpu.reg_write(REG['esp'],FRAME+4);start,stop=CALLER,CALLER+5
    else:start,stop=address,address+len(code)
    cpu.emu_start(start,stop,count=16)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    got={n:cpu.reg_read(r) for n,r in REG.items()}
    assert got['esp']==FRAME+(4 if private else 0);got['esp']=FRAME;assert got==regs
    pack_into('<H',data,16+field,tile)
    assert bytes(cpu.mem_read(record-16,len(data)))==bytes(data)
    assert bytes(cpu.mem_read(FRAME+(4 if private else 0),64-(4 if private else 0)))==stack[4:] if private else bytes(cpu.mem_read(FRAME,64))==stack
    return got,bytes(data)

def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    blob=(build/'pactile.obj').read_bytes();binder.verify_context(blob)
    pointers=read_le_fixups(ref)['pointers'];memory=image(ref);total=data=cases=0;mutations=[]
    specs=(('_activation_walls',32,18,0x567),('_activation_walls',32,18,0x568),('_activation_sprites',44,14,0x568))
    for (symbol,a,b,address),(name,stride,field,tile),public in zip(binder.SECTIONS,specs,binder.PUBLICS):
        body,refs=binder.bind_section(blob,symbol,address,{})
        assert body==ref[address+0x25600:address+0x25600+len(body)]
        verify_leaf_relocations(body,refs,pointers,address,code_bindings={});total+=len(body);data+=len(refs)
        private,fields=bind_leaf_details(blob,public,binder.DATA,address=PRIVATE,functions={})
        private=load(private,{at:v+DS for at,v in fields.items()})
        assert len(private)==10 and private[-1:]==b'\xc3'
        original=load(body,{at:v+DS for at,v in refs.items()});table=binder.DATA[name]
        for index in (0,1,255,4096 if stride==32 else 2048,8191 if stride==32 else 4095):
          for fill in (0,0xff,0xa5,0x5a):
           for flags in (0x202,0x246,0x8d7):
            before=replay(memory,original,address,table,stride,field,tile,index,fill,flags)
            after=replay(memory,private,PRIVATE,table,stride,field,tile,index,fill,flags,True)
            assert before==after;cases+=1
        # Wrong tile value and neighboring field stores must fail separately.
        for at in (-1,3):
            bad=bytearray(original);bad[at]^=1
            mutations.append((bad,address,table,stride,field,tile))
    assert (total,data,cases)==(27,3,180)
    for bad,address,table,stride,field,tile in mutations:
        try:replay(memory,bad,address,table,stride,field,tile,0,0xa5,0x8d7)
        except AssertionError:pass
        else:raise AssertionError('Tile oracle accepted mutation')
    print('PASS:27 tile C bytes,3 DATA;180 original/private CALL pairs;6 semantic mutations;valid wall/sprite indexes, two-byte writes, neighbor/stack/GPR/flag guards')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('build',type=Path)
    a=p.parse_args();main(a.exe,a.build)
