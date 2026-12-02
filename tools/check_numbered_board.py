"""Bounded numbered-board original, complete C context and production-placement replay."""
import argparse
from hashlib import sha256
from pathlib import Path
import struct
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
import verify_c_leaf
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from le_fixups import read_le_fixups
import bind_numbered_board as board
ENTRY, RAW, SIZE, DS, STACK, STOP = 0x276e5, 0x4cce5, 935, 0x80000, 0x3f0000, 0x3fff00

def u32(b,off):return struct.unpack_from('<I',b,off)[0]

def cases():
    result=[]
    for i in range(32):
        result.append(dict(number=i+1,x=(0,1000,-1,4095)[i%4]&0xffffffff,
            y=(0,2000,-1,4095)[(i//4)%4]&0xffffffff,angle=(0,90,1024,2047)[i%4],
            mode=(i//2)%2,mapx=3200+i,mapy=6400+i,mapangle=270,sector=3,
            tiletype=0xdeca0384,spawnid=0x7a5c0000|(4095 if i&1 else 19),
            tiles=[0]*4096,hitags=[0xac00|((j*37+i)&255) for j in range(4096)],
            chain=([0] if i%3==0 else [0,2,4] if i%3==1 else [])))
    for x,y in ((0,0),(1000,2000)):
        result.append(dict(result[0],x=x,y=y,mapfail=True))
    return result

def bound_images(exe,blob):
    assert sha256(exe).hexdigest()==TARGET_SHA256
    board.verify_context(blob)
    original=bytearray(exe[RAW:RAW+SIZE])
    pointers=read_le_fixups(exe)['pointers']
    sites=dict(pointers.between(ENTRY,ENTRY+SIZE))
    assert len(sites)==81
    for at,pointer in sites.items():
        # read_le_fixups uses absolute loaded CODE addresses as keys.
        offset=at-ENTRY
        struct.pack_into('<I',original,offset,u32(original,offset)+DS)
    placed=bytearray(original)
    count=le=0
    for symbol,a,b,address in board.SECTIONS:
        code,refs=board.bind_section(blob,symbol,address,{})
        assert code==exe[RAW+address-ENTRY:RAW+address-ENTRY+len(code)]
        verify_leaf_relocations(code,refs,pointers,address,code_bindings={})
        runtime=bytearray(code)
        for at,target in refs.items():struct.pack_into('<I',runtime,at,DS+target)
        placed[address-ENTRY:address-ENTRY+len(runtime)]=runtime
        count+=len(code);le+=len(refs)
    assert (count,le)==(468,39) and placed==original
    compiled,_=bind_leaf_details(blob,'load_numbered_board_',
        {name:value+DS for name,value in board.DATA.items()},address=ENTRY,functions=board.FUNCTIONS)
    return bytes(original),bytes(compiled),bytes(placed)
class Run:
 def __init__(self, code, original, case):
    self.m=Uc(UC_ARCH_X86,UC_MODE_32); self.m.mem_map(0,0x400000)
    self.m.mem_write(ENTRY,code); self.m.mem_write(STOP,b'\xcc'); self.case=case; self.calls=[]
    self.m.mem_write(STACK,struct.pack('<II',STOP,0x12345678))
    self.lower=bytes((i*37+19)&255 for i in range(0x100))
    self.upper=bytes((i*59+13)&255 for i in range(0x100))
    self.m.mem_write(STACK-0x200,self.lower);self.m.mem_write(STACK+8,self.upper)
    # deterministic initial data image, then scenario-controlled globals and aliases
    self.m.mem_write(DS,bytes(0x200000))
    def w16(off,v): self.m.mem_write(DS+off,struct.pack('<H',v&0xffff))
    def w32(off,v): self.m.mem_write(DS+off,struct.pack('<I',v&0xffffffff))
    w16(0x3be6,0x7733);w16(0x7f87e,0); self.m.mem_write(DS+0x2041,b'LEVEL.DAT\0')
    w16(0x2bfa,case['mode']); w16(0x2bf6,77); w16(0x5acfc,3); w16(0x6308c,case['angle'])
    w32(0x62f8c,0x1234); w32(0x5ae1c,0x87654321); w32(0x2300a0,0) # sine table below set
    for i in range(2048): w16(0x2300a0+2*i, ((i*97)%2048)-1024)
    for i in range(4096):
        w16(0x2040ae+44*i,case['tiles'][i]); w16(0x2040c6+44*i,case['hitags'][i]); w16(0x2040c8+44*i,case['hitags'][i]); w16(0x2040ca+44*i,case['hitags'][i])
    for i in range(16): w16(0x18fd78+2*i,-1)
    w16(0x19028a,case['chain'][0] if case['chain'] else -1)
    for i,n in enumerate(case['chain']): w16(0x18fd78+2*n,case['chain'][i+1] if i+1<len(case['chain']) else -1)
    # capture full DS-equivalent observable segment; all globals lie within this window.
    self.ds=bytes(self.m.mem_read(DS,0x360000))
    self.setup_hooks(original)
 def setup_hooks(self, original):
    m=self.m; labels={0x60333:'copy',0x60223:'append',0x601f3:'format',0x49f89:'map',0x542c4:'sector',0x26749:'restore',0x11035:'find',0x11073:'spawn',0x339b9:'motion',0x2e14f:'init',0x26a03:'error'}
    def rd(a,n): return bytes(m.mem_read(a,n))
    def word(a): return struct.unpack('<I',rd(a,4))[0]
    def ret(extra=0):
        if extra: m.reg_write(UC_X86_REG_ESP,m.reg_read(UC_X86_REG_ESP)+extra)
    def stub(name,addr,fn,extra=0):
        m.mem_write(addr,b'\xc3')
        def hook(_u,a,_s,_d):
            if a!=addr:return
            fn(); self.calls.append(name); ret(extra)
        m.hook_add(UC_HOOK_CODE,hook,begin=addr,end=addr)
    def copy():
        dst=m.reg_read(UC_X86_REG_EAX); src=m.reg_read(UC_X86_REG_EDX); b=rd(src,20).split(b'\0')[0]+b'\0'; m.mem_write(dst,b); self.calls.append(('copy',dst,src)); m.reg_write(UC_X86_REG_EAX,dst); m.reg_write(UC_X86_REG_EDX,0xd2d2d2d2)
    def append():
        dst=m.reg_read(UC_X86_REG_EAX); src=m.reg_read(UC_X86_REG_EDX); cur=rd(dst,64).split(b'\0')[0]; s=rd(src,16).split(b'\0')[0]; m.mem_write(dst+len(cur),s+b'\0'); self.calls.append(('append',dst,src))
    def fmt():
        esp=m.reg_read(UC_X86_REG_ESP); dst=word(esp+4); fmtp=word(esp+8); num=word(esp+12); b=(f'.G{num:02d}').encode()+b'\0'; m.mem_write(dst,b); self.calls.append(('format',dst,fmtp,num)); m.reg_write(UC_X86_REG_EAX,len(b)-1); m.reg_write(UC_X86_REG_EDX,0xd3d3d3d3)
    def loadmap():
        esp=m.reg_read(UC_X86_REG_ESP); ptrs=[m.reg_read(r) for r in (UC_X86_REG_EDX,UC_X86_REG_EBX,UC_X86_REG_ECX)]+[word(esp+4),word(esp+8)]
        vals=[casev for casev in (self.case['mapx'],self.case['mapy'],12345,self.case['mapangle'],self.case['sector'])]
        for j,(p,v) in enumerate(zip(ptrs,vals)):
            m.mem_write(p,struct.pack('<I',v&0xffffffff)[:2 if j>=3 else 4])
        self.calls.append(('load_map',tuple(ptrs),hex(esp),hex(word(esp)))); m.reg_write(UC_X86_REG_EAX,0xffffffff if self.case.get('mapfail') else 0)
        for reg in (UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX):m.reg_write(reg,0xa1b2c3d4)
    def sector(): self.calls.append(('update_sector',m.reg_read(UC_X86_REG_EAX),m.reg_read(UC_X86_REG_EDX),m.reg_read(UC_X86_REG_EBX))); m.mem_write(DS+0x5acfc,struct.pack('<h',self.case['sector'])); m.reg_write(UC_X86_REG_EBX,0xb2b2b2b2); m.reg_write(UC_X86_REG_EDX,0xd4d4d4d4);m.reg_write(UC_X86_REG_EAX,0xaabbccdd)
    def restore():
        assert struct.unpack('<h',rd(DS+0x3be6,2))[0]==0
        for index in range(4096):
            assert rd(DS+0x2040c6+44*index,6)==bytes(6)
        assert rd(DS+0x7dab8,501*2)==b'\xff'*(501*2)
        assert rd(DS+0x709dc,4096*2)==b'\xff'*(4096*2)
        # Populate after the clear pass, including first/last sprite indices.
        for i,tile,lotag,hitag in ((0,934,0,0x101),(17,935,0xff03,0x10f),(4095,937,0xff03,0x103)):
            for off,val in ((0x2040ae,tile),(0x2040c6,lotag),(0x2040c8,hitag),(0x2040ca,0)):
                m.mem_write(DS+off+44*i,struct.pack('<H',val&0xffff))
        self.calls.append(('restore_actor_sprites', (0,17,4095)));m.reg_write(UC_X86_REG_EAX,0xacacacac)
    def find(): self.calls.append(('find_sprite_type',m.reg_read(UC_X86_REG_EAX))); m.reg_write(UC_X86_REG_EAX,self.case['tiletype'])
    def spawn():
        pos=m.reg_read(UC_X86_REG_EDX); coords=struct.unpack('<3I',rd(pos,12)); self.calls.append(('spawn',m.reg_read(UC_X86_REG_EAX),coords,m.reg_read(UC_X86_REG_EBX))); m.reg_write(UC_X86_REG_EAX,self.case['spawnid']); m.reg_write(UC_X86_REG_EDX,0xd5d5d5d5); m.reg_write(UC_X86_REG_EBX,0xb3b3b3b3)
    def motion():
        self.calls.append(('setmotion',m.reg_read(UC_X86_REG_EAX),m.reg_read(UC_X86_REG_EDX),m.reg_read(UC_X86_REG_EBX),m.reg_read(UC_X86_REG_ECX),word(m.reg_read(UC_X86_REG_ESP)+4),word(m.reg_read(UC_X86_REG_ESP)+8),word(m.reg_read(UC_X86_REG_ESP)+12)))
        for reg in (UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX):m.reg_write(reg,0xabad1dea)
    def init(): self.calls.append(('init',m.reg_read(UC_X86_REG_EAX)));m.reg_write(UC_X86_REG_EAX,0xdedede01)
    def error(): self.calls.append(('error',m.reg_read(UC_X86_REG_EAX)));m.reg_write(UC_X86_REG_EAX,0xdedede02)
    # variable length stub table avoids interception of unrelated code with same address.
    for name,addr,fn,extra in [('copy_string',0x60333,copy,0),('append_string',0x60223,append,0),('format_string',0x601f3,fmt,0),('load_map',0x49f89,loadmap,8),('update_sector',0x542c4,sector,0),('restore_actor_sprites',0x26749,restore,0),('find_sprite_type',0x11035,find,0),('spawn_sprite_at_position',0x11073,spawn,0),('set_sprite_motion',0x339b9,motion,12),('initboardentry',0x2e14f,init,0),('report_error',0x26a03,error,0)]:
        m.mem_write(addr,b'\xc3' if not extra else b'\xc2'+struct.pack('<H',extra))
        def mk(fn,extra):
            def h(_u,a,_s,_d):
                fn()
            return h
        m.hook_add(UC_HOOK_CODE,mk(fn,extra),begin=addr,end=addr)
 def go(self):
    saved={r:self.m.reg_read(r) for r in (UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)}
    self.m.reg_write(UC_X86_REG_EAX,self.case['number']); self.m.reg_write(UC_X86_REG_EDX,self.case['x']); self.m.reg_write(UC_X86_REG_EBX,self.case['y']); self.m.reg_write(UC_X86_REG_ECX,self.case['angle']); self.m.reg_write(UC_X86_REG_ESP,STACK)
    self.m.emu_start(ENTRY,STOP,count=300000)
    assert self.m.reg_read(UC_X86_REG_EIP)==STOP, (hex(self.m.reg_read(UC_X86_REG_EIP)), self.calls[-8:])
    assert self.m.reg_read(UC_X86_REG_ESP)==STACK+8
    assert all(self.m.reg_read(r)==v for r,v in saved.items())
    assert bytes(self.m.mem_read(STACK-0x200,0x100))==self.lower
    assert bytes(self.m.mem_read(STACK+8,0x100))==self.upper
    def half(offset):return struct.unpack('<h',self.m.mem_read(DS+offset,2))[0]
    assert half(0x7def0)==3
    assert [half(0x7497c+2*i) for i in (1,2,3)]==[0,17,4095]
    assert bytes(self.m.mem_read(DS+0x7496c+1,3))==bytes(3)
    assert [half(0x7494c+2*i) for i in (1,15,3)]==[0,17,4095]
    assert half(0x7deca)==2 and [half(0x1cf6c+2*i) for i in (0,1)]==[17,4095]
    assert [c[1] for c in self.calls if isinstance(c,tuple) and c[0]=='init']==self.case['chain']

    return bytes(self.m.mem_read(DS,0x360000)),self.calls

def main(exe,build):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    images=bound_images(exe.read_bytes(),(build/'numboard.obj').read_bytes())
    for index,case in enumerate(cases()):
        observed=[]
        for stream,code in enumerate(images):
            run=Run(code,stream==0,case)
            for register,value in ((UC_X86_REG_ESI,0x51515151),(UC_X86_REG_EDI,0x62626262),(UC_X86_REG_EBP,0x73737373)):
                run.m.reg_write(register,value)
            observed.append(run.go())
        assert observed[0]==observed[1]==observed[2],index
    # Behavioral controls operate after exact validation and receive no placement credit.
    changed=bytearray(images[1]);field=struct.pack('<I',DS+0x2040c8)
    assert changed[:373].count(field)==1
    site=changed[:373].index(field);struct.pack_into('<I',changed,site,DS+0x2040ca)
    for mutation in (bytes(changed),images[1][:-2]+bytes(2)):
        try:Run(mutation,False,cases()[0]).go()
        except AssertionError:pass
        else:raise AssertionError('Numbered replay accepted clear/RET4 mutation')
    print('PASS:468 compiler-generated bytes,39 DATA LE sites; full935-byte owner/81 LE targets; '
          '34 original/private/placed cases compare3538944 data bytes,call arguments,executed RET/RET8/RET12,'
          'callee saves,RET4 and stack guards; clear/cleanup mutations rejected; engine/file callbacks modeled,including returning fatal reporter; no actual DOS file I/O')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
