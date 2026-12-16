"""Compare graphics row movement with modeled device callbacks."""
import argparse
from pathlib import Path
import struct,random,hashlib
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn import x86_const as r
import verify_c_leaf as v
from compare_exe import TARGET_SHA256
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('executable', type=Path)
parser.add_argument('object', type=Path)
args=parser.parse_args()
image=args.executable.read_bytes()
assert hashlib.sha256(image).hexdigest()==TARGET_SHA256
s,p,n,_,fix=v.parsed_leaf_object(args.object.read_bytes())
v.FUNCTION_ADDRESSES['graphics_stack_limit_']=0x71b86
v.DATA_OFFSETS.update(_graphics_colors=0x289206, _video_device=0x289212)
code=bytearray(s[1]['data']); CODE=0x100000
assert len(code)==307 and hashlib.sha256(code).hexdigest()=='4b82d4fe5f2f8a3f15c4f73832c5f13c0af41d4eed8e65e99a7093dba28a5c3d'
for f in fix:
 name=n[f.target[1]]
 target=(v.FUNCTION_ADDRESSES if f.relative else v.DATA_OFFSETS)[name]
 val=(target-(CODE+f.offset+4)) & 0xffffffff if f.relative else target
 code[f.offset:f.offset+4]=struct.pack('<I',val)
STACK,STOP,GDT,DEVICE,VIDEO=0x500800,0x3ff000,0x400000,0x220000,0x300000
LOCATE,DRAW,CAPTURE=0x120000,0x120100,0x120200
ARGS=(r.UC_X86_REG_EAX,r.UC_X86_REG_EDX,r.UC_X86_REG_EBX,r.UC_X86_REG_ECX)
def run(entry,case,limit=0x2000):
 source,dest,step,count,left,right,planes=case
 u=Uc(UC_ARCH_X86,UC_MODE_32); u.mem_map(0,0x600000)
 u.mem_write(0,image[0x25600:0x25600+0x80000]); u.mem_write(CODE,bytes(code))
 u.mem_write(GDT+16,bytes.fromhex('ffff00000093cf00'))
 u.mem_write(GDT+24,bytes.fromhex('ffff00000093cf00'))
 u.reg_write(r.UC_X86_REG_GDTR,(0,GDT,0x1f,0))
 for reg in (r.UC_X86_REG_DS,r.UC_X86_REG_ES,r.UC_X86_REG_SS): u.reg_write(reg,0x10)
 def put(a,fmt,*x): u.mem_write(a,struct.pack(fmt,*x))
 def read(a,fmt): return struct.unpack(fmt,u.mem_read(a,struct.calcsize(fmt)))[0]
 def glob(n): return v.DATA_OFFSETS[n]
 put(STACK,'<III',STOP,left & 0xffffffff,right & 0xffffffff)
 put(glob('_video_device'),'<I',DEVICE)
 put(DEVICE+0x10,'<I',LOCATE); put(DEVICE+0x40,'<I',DRAW); put(DEVICE+0x44,'<I',CAPTURE)
 put(glob('_graphics_colors'),'<h',planes); put(glob('_graphics_error'),'<h',0)
 put(glob('_drawing_action'),'<h',2); put(glob('_pixel_selector'),'<H',0x18)
 initial=bytes((i*37+11)&255 for i in range(0x10000)); u.mem_write(VIDEO,initial)
 for reg,val in zip(ARGS,(source,dest,step,count)): u.reg_write(reg,val & 0xffffffff)
 for reg,val in ((r.UC_X86_REG_ESI,0x11223344),(r.UC_X86_REG_EDI,0x55667788),(r.UC_X86_REG_EBP,0x12345678),(r.UC_X86_REG_ESP,STACK)):
  u.reg_write(reg,val)
 calls=[]; width=right-left+1; rowbytes=(((width+7)//8)*planes+3)&~3
 def hook(cpu,addr,size,_):
  funcs={v.FUNCTION_ADDRESSES['bitmap_row_bytes_']:'measure',
         v.FUNCTION_ADDRESSES['graphics_stack_limit_']:'limit',
         v.FUNCTION_ADDRESSES['set_drawing_action_']:'action',
         v.FUNCTION_ADDRESSES['begin_graphics_device_']:'begin',
         v.FUNCTION_ADDRESSES['end_graphics_device_']:'end',
         LOCATE:'locate',DRAW:'draw',CAPTURE:'capture'}
  if addr not in funcs: return
  name=funcs[addr]; a,d,b,c=(cpu.reg_read(reg) for reg in ARGS)
  result=None
  if name=='measure': result=((width+7)//8)*planes
  elif name=='limit': result=STACK-limit
  elif name=='action':
   old=read(glob('_drawing_action'),'<H'); calls.append((name,a&65535,old))
   put(glob('_drawing_action'),'<H',{4:1,1:2,0:3}.get(a&65535,0)); result=old
  elif name in ('begin','end'): calls.append((name,))
  elif name=='locate':
   x,y=struct.unpack('<hh',struct.pack('<HH',a&65535,d&65535))
   calls.append((name,x,y,b&65535))
   put(glob('_pixel_address'),'<I',VIDEO+(y+100)*128+(x+100)//8)
   put(glob('_pixel_bit_offset'),'<h',x&7)
  elif name=='capture':
   ptr=cpu.reg_read(r.UC_X86_REG_EDI); es=cpu.reg_read(r.UC_X86_REG_ES)
   calls.append((name,a-VIDEO,d&65535,b&65535,c&65535,es))
   assert es==0x10
   cpu.mem_write(ptr,bytes(cpu.mem_read(a,rowbytes)))
  elif name=='draw':
   ptr=cpu.reg_read(r.UC_X86_REG_EDI); es=cpu.reg_read(r.UC_X86_REG_ES)
   data=bytes(cpu.mem_read(a,rowbytes)); calls.append((name,d&65535,b&65535,ptr-VIDEO,es,data))
   assert es==0x18
   cpu.mem_write(ptr,data)
  if name in ('locate','capture','draw'):
   for reg in ARGS: cpu.reg_write(reg,0xaabbccdd)
   if name in ('capture','draw'): cpu.reg_write(r.UC_X86_REG_EDI,0x11223344)
  elif result is not None: cpu.reg_write(r.UC_X86_REG_EAX,result & 0xffffffff)
  sp=cpu.reg_read(r.UC_X86_REG_ESP); ret=read(sp,'<I')
  cpu.reg_write(r.UC_X86_REG_ESP,sp+4); cpu.reg_write(r.UC_X86_REG_EIP,ret)
 u.hook_add(UC_HOOK_CODE,hook); u.emu_start(entry,STOP,count=5000)
 assert u.reg_read(r.UC_X86_REG_EIP)==STOP
 assert u.reg_read(r.UC_X86_REG_ESP)==STACK+12
 assert [u.reg_read(x) for x in (r.UC_X86_REG_ESI,r.UC_X86_REG_EDI,r.UC_X86_REG_EBP,r.UC_X86_REG_ES)]==[0x11223344,0x55667788,0x12345678,0x10]
 return calls,bytes(u.mem_read(VIDEO,0x10000)),read(glob('_drawing_action'),'<H'),read(glob('_graphics_error'),'<H')
rng=random.Random(75)
cases=[(s,d,step,count,l,l+w-1,p) for s,d,step in ((0,10,1),(10,0,-1),(1,1,1))
       for count in (0,1,3) for l,w in ((0,1),(3,8),(7,19)) for p in (1,2,4)]
for case in cases:
 a,b=run(0x6f796,case),run(CODE,case)
 assert a==b,(case,a[0],b[0])
for case in cases[::9]:
 for limit in (300, 330, 350, 400):
  a,b=run(0x6f796,case,limit),run(CODE,case,limit)
  assert a==b,(case,limit,a[0],b[0])
print('PASS:',len(cases)+len(cases[::9])*4,'graphics row comparisons')
