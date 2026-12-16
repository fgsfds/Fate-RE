"""Compare text and bitmap character rendering with modeled graphics callbacks."""
import argparse
from pathlib import Path
import struct,hashlib
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn import x86_const as r
import verify_c_leaf as v
from compare_exe import TARGET_SHA256
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('executable',type=Path)
parser.add_argument('object',type=Path)
args=parser.parse_args()
image=args.executable.read_bytes()
assert hashlib.sha256(image).hexdigest()==TARGET_SHA256
s,p,n,_,fix=v.parsed_leaf_object(args.object.read_bytes())
code=bytearray(s[1]['data']); CODE=0x100000
assert len(code)==558 and hashlib.sha256(code).hexdigest()=='4688e55129dd0bca59fbae165c246eb424d2a91c0d08a67449c92a2c967f8f1b'
for f in fix:
 name=n[f.target[1]]; target=(v.FUNCTION_ADDRESSES if f.relative else v.DATA_OFFSETS)[name]
 val=(target-(CODE+f.offset+4)) & 0xffffffff if f.relative else target
 code[f.offset:f.offset+4]=struct.pack('<I',val)
STACK,STOP,GDT,DEV=0x600800,0x3ff000,0x500000,0x220000
LOC,DRAW=0x120000,0x120100
VIDEO,BIOS,TEXT=0x400000,0x410000,0x420000
ARGS=(r.UC_X86_REG_EAX,r.UC_X86_REG_EDX,r.UC_X86_REG_EBX,r.UC_X86_REG_ECX)
def desc(base,access):
 value=0xffff | ((base & 0xffff)<<16) | (((base>>16)&255)<<32) | (access<<40) | (0xcf<<48) | (((base>>24)&255)<<56)
 return value.to_bytes(8,'little')
def run(entry,case):
 graphics,mode,cell,attr,palette,char=case
 u=Uc(UC_ARCH_X86,UC_MODE_32); u.mem_map(0,0x800000)
 u.mem_write(0,image[0x25600:0x25600+0x80000]); u.mem_write(CODE,bytes(code))
 for index,base,access in ((1,0,0x9b),(2,0,0x93),(3,VIDEO,0x93),(4,BIOS,0x93),(5,TEXT,0x93)):
  u.mem_write(GDT+index*8,desc(base,access))
 u.reg_write(r.UC_X86_REG_GDTR,(0,GDT,0x2f,0))
 for reg,sel in ((r.UC_X86_REG_CS,8),(r.UC_X86_REG_DS,16),(r.UC_X86_REG_ES,16),(r.UC_X86_REG_SS,16)):
  u.reg_write(reg,sel)
 def put(a,fmt,*x): u.mem_write(a,struct.pack(fmt,*x))
 def read(a,fmt): return struct.unpack(fmt,u.mem_read(a,struct.calcsize(fmt)))[0]
 def glob(n): return v.DATA_OFFSETS[n]
 def setg(n,fmt,x): put(glob(n),fmt,x)
 for n,fmt,x in (('_graphics_active','<B',graphics),('_video_mode','<H',mode),('_text_attribute','<B',attr),
  ('_palette_size','<H',palette),('_pixel_height','<H',cell*25),('_text_rows','<H',25),('_text_columns','<H',80),
  ('_active_text_page','<H',1),('_bios_data_selector','<H',0x20),('_bios_data_offset','<I',0x400),
  ('_mono_text_selector','<H',0x28),('_color_text_selector','<H',0x28),
  ('_mono_text_offset','<I',0x1000),('_color_text_offset','<I',0x2000),('_video_device','<I',DEV),
  ('_drawing_action','<H',2)):
  setg(n,fmt,x)
 put(BIOS+0x44c,'<H',0x1000); put(DEV+0x10,'<I',LOC); put(DEV+0x3c,'<I',DRAW)
 for n in ('_font_8_rows','_font_14_rows'):
  u.mem_write(glob(n),bytes((i*37+11)&255 for i in range(3584)))
 put(STACK,'<I',STOP)
 for reg,val in zip(ARGS,(3,5,char,0x12345678)): u.reg_write(reg,val)
 for reg,val in ((r.UC_X86_REG_ESI,0x11223344),(r.UC_X86_REG_EDI,0x55667788),(r.UC_X86_REG_EBP,0x12345678),(r.UC_X86_REG_ESP,STACK)):
  u.reg_write(reg,val)
 calls=[]
 funcs={v.FUNCTION_ADDRESSES['set_drawing_action_']:'action',v.FUNCTION_ADDRESSES['clear_graphics_region_']:'clear',
        v.FUNCTION_ADDRESSES['begin_graphics_device_']:'begin',v.FUNCTION_ADDRESSES['end_graphics_device_']:'end',
        LOC:'locate',DRAW:'draw'}
 def hook(cpu,addr,size,_):
  if addr not in funcs: return
  name=funcs[addr]; a,d,b,c=(cpu.reg_read(reg) for reg in ARGS)
  result=None
  if name=='action':
   old=read(glob('_drawing_action'),'<H'); calls.append((name,a&65535,old))
   setg('_drawing_action','<H',{4:1,1:2,0:3}.get(a&65535,0)); result=old
  elif name=='clear': calls.append((name,a,d,b,c))
  elif name in ('begin','end'): calls.append((name,))
  elif name=='locate':
   calls.append((name,a&65535,d&65535,b&65535))
   setg('_pixel_address','<I',0x1000+(d&65535)*100+(a&65535))
   put(glob('_pixel_address')+4,'<H',0x18)
  elif name=='draw':
   calls.append((name,a&65535,d&65535,c&65535,b&255,cpu.reg_read(r.UC_X86_REG_EDI),cpu.reg_read(r.UC_X86_REG_ES)))
  if name in ('locate','draw'):
   for reg in ARGS[:3]: cpu.reg_write(reg,0xaabbccdd)
   if name=='draw':
    cpu.reg_write(r.UC_X86_REG_ECX,0xaabbccdd); cpu.reg_write(r.UC_X86_REG_EDI,0x11223344)
  elif result is not None: cpu.reg_write(r.UC_X86_REG_EAX,result)
  sp=cpu.reg_read(r.UC_X86_REG_ESP); ret=read(sp,'<I')
  cpu.reg_write(r.UC_X86_REG_ESP,sp+4); cpu.reg_write(r.UC_X86_REG_EIP,ret)
 u.hook_add(UC_HOOK_CODE,hook); u.emu_start(entry,STOP,count=10000)
 assert u.reg_read(r.UC_X86_REG_EIP)==STOP
 assert u.reg_read(r.UC_X86_REG_ESP)==STACK+4
 assert [u.reg_read(x) for x in (r.UC_X86_REG_ECX,r.UC_X86_REG_ESI,r.UC_X86_REG_EDI,r.UC_X86_REG_EBP,r.UC_X86_REG_ES)]==[0x12345678,0x11223344,0x55667788,0x12345678,16]
 return calls,bytes(u.mem_read(TEXT,0x10000)),read(glob('_drawing_action'),'<H')
cases=[(g,m,h,a,p,ch) for g in (0,1) for m in (7,3) for h in (8,10,14,16,20)
       for a,p in ((7,16),(0x87,16),(0x87,256)) for ch in (0,65)]
for case in cases:
 a,b=run(0x6f9a9,case),run(CODE,case)
 assert a==b,(case,a[0],b[0])
print('PASS:',len(cases),'renderer comparisons')
