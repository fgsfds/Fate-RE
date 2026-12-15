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
from verify_c_suite import verify_group_layout

PUBLIC = 'load_numbered_board_'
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
    # The callback can change the angle, including bits beyond the 11-bit table index.
    for angle in (0x7ff, 0x800, 0x8000, 0xffff):
        result.append(dict(result[7], mode=1, spawn_angle=angle, spawnid=0x7a5c8001))
    return result

def bound_images(exe,blob):
    assert sha256(exe).hexdigest()==TARGET_SHA256
    verify_group_layout(blob, SIZE, [(PUBLIC, 0)])
    original=bytearray(exe[RAW:RAW+SIZE])
    pointers=read_le_fixups(exe)['pointers']
    sites=dict(pointers.between(ENTRY,ENTRY+SIZE))
    assert len(sites)==81
    for at,pointer in sites.items():
        # read_le_fixups uses absolute loaded CODE addresses as keys.
        offset=at-ENTRY
        struct.pack_into('<I',original,offset,u32(original,offset)+DS)
    assert original[0x279d3-ENTRY:0x279d8-ENTRY]==b'\xe9'+struct.pack('<i',0x27a5a-0x279d8)
    assert original[0x27a60-ENTRY:0x27a66-ENTRY]==bytes.fromhex('0f8c')+struct.pack('<i',0x279d8-0x27a66)
    # Bind the full object twice. No byte in either candidate comes from the EXE.
    code, refs = bind_leaf_details(blob, PUBLIC, verify_c_leaf.DATA_OFFSETS, address=ENTRY,
                                   functions=verify_c_leaf.FUNCTION_ADDRESSES)
    assert len(refs) == 81 and code == exe[RAW:RAW+SIZE]
    verify_leaf_relocations(code, refs, pointers, ENTRY)
    placed = bytearray(code)
    for at, target in refs.items():
        struct.pack_into('<I', placed, at, DS + target)
    live = {name: value + DS for name, value in verify_c_leaf.DATA_OFFSETS.items()}
    compiled, _ = bind_leaf_details(blob, PUBLIC, live, address=ENTRY,
                                    functions=verify_c_leaf.FUNCTION_ADDRESSES)
    assert compiled == placed == original
    return bytes(original), bytes(compiled), bytes(placed)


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
        filename=m.reg_read(UC_X86_REG_EAX)
        filename_bytes=rd(filename,64).split(b'\0')[0]
        assert filename==DS+0x1e5ac
        assert filename_bytes==b'LEVEL.DAT'+f'.G{self.case["number"]:02d}'.encode()
        esp=m.reg_read(UC_X86_REG_ESP); ptrs=[m.reg_read(r) for r in (UC_X86_REG_EDX,UC_X86_REG_EBX,UC_X86_REG_ECX)]+[word(esp+4),word(esp+8)]
        vals=[casev for casev in (self.case['mapx'],self.case['mapy'],12345,self.case['mapangle'],self.case['sector'])]
        for j,(p,v) in enumerate(zip(ptrs,vals)):
            m.mem_write(p,struct.pack('<I',v&0xffffffff)[:2 if j>=3 else 4])
        self.calls.append(('load_map',filename,filename_bytes,tuple(ptrs),hex(esp),hex(word(esp)))); m.reg_write(UC_X86_REG_EAX,0xffffffff if self.case.get('mapfail') else 0)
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
    angle_reads = []
    def spawn():
        from unicorn import UC_HOOK_MEM_READ
        address = DS + 0x6308c
        if 'spawn_angle' in self.case:
            m.mem_write(address, struct.pack('<H', self.case['spawn_angle']))
        m.hook_add(UC_HOOK_MEM_READ, lambda u, kind, at, width, value, context:
                   angle_reads.append((at, width)), begin=address, end=address+1)
        pos=m.reg_read(UC_X86_REG_EDX); coords=struct.unpack('<3I',rd(pos,12)); self.calls.append(('spawn',m.reg_read(UC_X86_REG_EAX),coords,m.reg_read(UC_X86_REG_EBX))); m.reg_write(UC_X86_REG_EAX,self.case['spawnid']); m.reg_write(UC_X86_REG_EDX,0xd5d5d5d5); m.reg_write(UC_X86_REG_EBX,0xb3b3b3b3)
    def motion():
        assert angle_reads == [(DS + 0x6308c, 2)] * 2
        custom = self.case['x'] and self.case['y']
        angle = self.case.get('spawn_angle', self.case['angle'] if custom else self.case['mapangle'])
        def velocity(index):
            sample = ((index & 2047) * 97) % 2048 - 1024
            return (sample * 512) & 0xffffffff
        sprite = self.case['spawnid'] & 0xffff
        assert rd(DS + 0x2bf8, 2) == struct.pack('<H', sprite)
        assert m.reg_read(UC_X86_REG_EAX) == (((sprite ^ 0x8000) - 0x8000) & 0xffffffff)
        assert m.reg_read(UC_X86_REG_EDX) == velocity(angle + 512)
        assert m.reg_read(UC_X86_REG_EBX) == velocity(angle)
        assert m.reg_read(UC_X86_REG_ECX) == 0
        assert struct.unpack('<III', rd(m.reg_read(UC_X86_REG_ESP) + 4, 12)) == (1024, 1024, 0)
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
    assert sum(call[0] == 'setmotion' for call in self.calls) == int(bool(self.case['mode']))
    assert half(0x7def0)==3
    assert [half(0x7497c+2*i) for i in (1,2,3)]==[0,17,4095]
    assert bytes(self.m.mem_read(DS+0x7496c+1,3))==bytes(3)
    assert [half(0x7494c+2*i) for i in (1,15,3)]==[0,17,4095]
    assert half(0x7deca)==2 and [half(0x1cf6c+2*i) for i in (0,1)]==[17,4095]
    assert [c[1] for c in self.calls if isinstance(c,tuple) and c[0]=='init']==self.case['chain']

    return bytes(self.m.mem_read(DS,0x360000)),self.calls

def check_tag_predicates(images):
    """Independent bounded scalar oracle for the 103-byte predicate block."""
    entry,size=0x279d8,103
    original=images[0][entry-ENTRY:entry-ENTRY+size]
    placed=images[2][entry-ENTRY:entry-ENTRY+size]
    compiled=images[1][entry-ENTRY:entry-ENTRY+size]
    assert images[0][entry-ENTRY+size:entry-ENTRY+size+2]==bytes.fromhex('7518')
    registers=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
               UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
    from unicorn import UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE
    number=0
    for tile in (-32768,0,933,934,935,936,937,938,32767):
      for hitag in (-32768,-1,0,1,2,3,15,16,255,256,257,0x7f0f):
       for low in (0,2,3,4,255):
        index=(0,1,17,4095)[number%4];before=number%15
        lotag=((0,0x8000,0xff00,0x100)[number%4]|low)&0xffff
        source=bytearray((i*47+number)&255 for i in range(44))
        struct.pack_into('<h',source,14,tile);struct.pack_into('<H',source,38,lotag)
        struct.pack_into('<H',source,40,hitag&0xffff)
        region=bytes((i*59+number)&255 for i in range(80))
        sprite=DS+0x2040a0+44*index;state=DS+0x7494c;count_address=DS+0x7def0
        expected=bytearray(region);after=before;reads=[(sprite+14,2)];writes=[]
        if 934<=tile<=937:
            after+=1
            struct.pack_into('<h',expected,0x30+2*after,index)
            expected[0x20+after]=0
            reads.append((count_address,2))
            writes.extend([(count_address,2,after),(state+0x30+2*after,2,index),(state+0x20+after,1,0)])
        reads.append((sprite+40,2))
        if 1<=hitag&255<=15:
            struct.pack_into('<h',expected,2*(hitag&255),index)
            writes.append((state+2*(hitag&255),2,index))
        reads.append((sprite+38,2))
        result=(low-3)&0xffffffff
        flags=int(low<3)|(4 if (result&255).bit_count()%2==0 else 0)|((low^3^result)&16)
        flags|=(64 if result==0 else 0)|((result>>24)&128)
        for stream,code in enumerate((original,placed,bytes(compiled))):
            u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(0,0x400000)
            start=0x380000 if stream==2 else entry;u.mem_write(start,code)
            u.mem_write(sprite,bytes(source));u.mem_write(state,region)
            u.mem_write(count_address,struct.pack('<h',before))
            frame=bytes((i*31+number)&255 for i in range(128));u.mem_write(STACK,frame)
            initial={r:0x17283940+i*0x112233 for i,r in enumerate(registers)}
            initial[UC_X86_REG_ECX]=index
            for r,value in initial.items():u.reg_write(r,value)
            u.reg_write(UC_X86_REG_ESP,STACK);u.reg_write(UC_X86_REG_EFLAGS,0xad7)
            observed_reads=[];observed_writes=[]
            u.hook_add(UC_HOOK_MEM_READ,lambda _u,_a,address,width,_v,_d:observed_reads.append((address,width)))
            u.hook_add(UC_HOOK_MEM_WRITE,lambda _u,_a,address,width,value,_d:observed_writes.append((address,width,value&((1<<(8*width))-1))))
            u.emu_start(start,start+size,count=100)
            output=dict(initial);output[UC_X86_REG_EAX]=low
            if 934<=tile<=937:output[UC_X86_REG_EDX]=0
            assert u.reg_read(UC_X86_REG_EIP)==start+size and u.reg_read(UC_X86_REG_ESP)==STACK
            assert {r:u.reg_read(r) for r in registers}==output
            assert u.reg_read(UC_X86_REG_EFLAGS)&0x8d5==flags
            assert bytes(u.mem_read(state,80))==expected
            assert struct.unpack('<h',u.mem_read(count_address,2))[0]==after
            assert bytes(u.mem_read(sprite,44))==source and bytes(u.mem_read(STACK,128))==frame
            assert observed_reads==reads and observed_writes==writes
        number+=1
    assert number==540
    return number

def check_append(images,blob,reference):
    from unicorn import UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE
    entry=0x27a41;size=24;private=0x380000;caller=0x37ff00
    # The standalone implementation is independent evidence, never an extra placement.
    symbol = 'append_numbered_tag_'
    verify_group_layout(blob, size + 1, [(symbol, 0)])
    helper, refs = bind_leaf_details(blob, symbol, verify_c_leaf.DATA_OFFSETS, address=entry)
    assert len(refs) == 3 and len(helper) == size + 1 and helper[-1] == 0xc3
    verify_leaf_relocations(helper[:size], refs, read_le_fixups(reference)['pointers'], entry)
    full=bytearray(helper)
    for site,target in refs.items():struct.pack_into('<I',full,site,DS+target)
    original=images[0][entry-ENTRY:entry-ENTRY+size]
    placed=images[2][entry-ENTRY:entry-ENTRY+size]
    assert full[:size] == original == placed
    regs=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
          UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
    cases=0
    for count in range(16):
      for index in (0,1,17,4095):
       for high in (0,0x11220000,0xffff0000,0xffffffff):
        region=bytes((i*71+count)&255 for i in range(64))
        for stream,code in enumerate((original,placed,bytes(full[:24]),bytes(full))):
            u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(0,0x400000)
            start=private if stream>=2 else entry
            u.mem_write(start,code);u.mem_write(DS+0x1cf6c,region)
            u.mem_write(DS+0x7deca,struct.pack('<h',count))
            frame=bytes((i*59+index)&255 for i in range(128));u.mem_write(STACK-64,frame)
            initial={r:0x17283940+i*0x112233 for i,r in enumerate(regs)}
            initial[UC_X86_REG_EAX]=high;initial[UC_X86_REG_ECX]=index
            for r,value in initial.items():u.reg_write(r,value)
            incoming_flags=0xad6|(count&1)
            u.reg_write(UC_X86_REG_ESP,STACK);u.reg_write(UC_X86_REG_EFLAGS,incoming_flags)
            reads=[];writes=[]
            u.hook_add(UC_HOOK_MEM_READ,lambda _u,_a,address,width,_v,_d:reads.append((address,width)))
            u.hook_add(UC_HOOK_MEM_WRITE,lambda _u,_a,address,width,value,_d:writes.append((address,width,value&((1<<(8*width))-1))))
            if stream==3:
                u.mem_write(caller,b"\xe8"+struct.pack('<i',private-caller-5))
                u.emu_start(caller,caller+5,count=40);stop=caller+5
            else:
                u.emu_start(start,start+size,count=40);stop=start+size
            expected=dict(initial);expected[UC_X86_REG_EAX]=(high&0xffff0000)|(count+1)
            expected[UC_X86_REG_EDX]=count
            assert {r:u.reg_read(r) for r in regs}==expected
            result=expected[UC_X86_REG_EAX]
            flags=(incoming_flags&1)|(4 if (result&255).bit_count()%2==0 else 0)
            flags|=(16 if count==15 else 0)|((result>>24)&128)
            assert u.reg_read(UC_X86_REG_EFLAGS)&0x8d5==flags
            assert u.reg_read(UC_X86_REG_EIP)==stop and u.reg_read(UC_X86_REG_ESP)==STACK
            expected_region=bytearray(region);struct.pack_into('<h',expected_region,count*2,index)
            assert bytes(u.mem_read(DS+0x1cf6c,64))==expected_region
            assert struct.unpack('<h',u.mem_read(DS+0x7deca,2))[0]==count+1
            expected_reads=[(DS+0x7deca,2)]
            expected_writes=[(DS+0x1cf6c+count*2,2,index),(DS+0x7deca,2,count+1)]
            expected_frame=bytearray(frame)
            if stream==3:
                expected_reads.append((STACK-4,4))
                expected_writes.insert(0,(STACK-4,4,caller+5))
                struct.pack_into('<I',expected_frame,60,caller+5)
            assert bytes(u.mem_read(STACK-64,128))==expected_frame
            assert reads==expected_reads and writes==expected_writes
        cases+=1
    return cases

def main(exe,build):
    if not __debug__:raise RuntimeError('Assertions must remain enabled')
    blob=(build/'numboard.obj').read_bytes()
    append_blob=(build/'ntagadd.obj').read_bytes()
    reference=exe.read_bytes()
    images=bound_images(reference,blob)
    assert check_append(images,append_blob,reference)==256
    assert check_tag_predicates(images)==540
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
    print('PASS: 935 compiler-generated bytes, 81 DATA LE targets, 13 calls. '
          '256 append cases including CALL/RET, 540 predicates with access, register and flag checks. '
          '38 full runs per image include post-spawn angle changes, signed sprite handles and both origins. '
          'Compared 3,538,944 DATA bytes, arguments, RET/RET8/RET12, callee saves, RET4 and stack guards. '
          'Clear and cleanup mutations rejected. Engine and file callbacks modeled.')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
