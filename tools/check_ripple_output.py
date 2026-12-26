"""Check ripple output row/frame and packed-word pointer handoffs."""
import argparse,json,struct
from pathlib import Path
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from check_start_hook import DS
from ripple_fixture import BASE,Ripple
from verify_c_leaf import DATA_OFFSETS
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--exe',type=Path,required=True);p.add_argument('--build',type=Path,required=True)
p.add_argument('--output',type=Path,required=True);a=p.parse_args()
native=Ripple(a.exe.read_bytes(),a.build).loaded
codes={'row':native[563:594],'store':native[808:816]}
STACK,STOP=0x3ff000,0x3fff00
def exercise(code,kind,row=0,index=0,alignment=0,word=0):
 entry=0x2ed8a if kind=='row' else 0x2ee7f
 cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(entry,code+b'\xc3')
 frame=struct.pack('<6I',STOP,0x12345678,0x23456789,0x3456789a,0x456789ab,0x56789abc)
 cpu.mem_write(STACK,frame);cpu.reg_write(UC_X86_REG_ESP,STACK)
 regs=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
 expected={r:0xabc00000+i for i,r in enumerate(regs)}
 for r,v in expected.items():cpu.reg_write(r,v)
 plane=DS+0x6331c;cpu.mem_write(plane-1,b'\x5a'*17162)
 if kind=='row':
  cpu.reg_write(UC_X86_REG_EBP,row);expected[UC_X86_REG_EBP]=row
  start=plane+(row+1)*132+1
  expected.update({UC_X86_REG_EAX:start,UC_X86_REG_ECX:start,UC_X86_REG_EDX:start+128})
  want_frame=bytearray(frame);struct.pack_into('<I',want_frame,4,start+128)
 else:
  tile=0x300000+alignment;out=tile+index*4
  cursor=plane+(index//32+1)*132+1+(index%32)*4
  cpu.mem_write(tile-16,b'\xa7'*16416)
  for r,v in ((UC_X86_REG_EAX,word),(UC_X86_REG_ESI,out),(UC_X86_REG_ECX,cursor)):cpu.reg_write(r,v)
  expected.update({UC_X86_REG_EAX:word,UC_X86_REG_ESI:out+4,UC_X86_REG_ECX:cursor+4})
  want_frame=frame
 cpu.emu_start(entry,STOP,count=80)
 assert cpu.reg_read(UC_X86_REG_EIP)==STOP and cpu.reg_read(UC_X86_REG_ESP)==STACK+4
 assert all(cpu.reg_read(r)==v for r,v in expected.items())
 assert cpu.mem_read(STACK,len(frame))==want_frame
 assert cpu.mem_read(plane-1,17162)==b'\x5a'*17162
 if kind=='store':
  want=bytearray(b'\xa7'*16416);struct.pack_into('<I',want,16+index*4,word)
  assert cpu.mem_read(tile-16,16416)==want
for row in range(128):exercise(codes['row'],'row',row=row)
count=0
for index in (0,31,32,4095):
 for alignment in range(4):
  for word in (0,0xffffffff,0x12345678,0x8055aa00):
   exercise(codes['store'],'store',index=index,alignment=alignment,word=word);count+=1
for kind,offset in (('row',28),('store',2)):
 changed=bytearray(codes[kind]);assert changed[offset]==4;changed[offset]=8
 try:exercise(bytes(changed),kind)
 except AssertionError:pass
 else:raise AssertionError('Output handoff mutation escaped')
controls={key:(BASE+start,native[start:end]) for key,start,end in (
 ('begin',358,365),('word_guard',816,826),('increment',826,827),('row_guard',827,845))}

def control(kind,left=0,right=0,frame_count=0):
 entry,code=controls[kind]
 cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(entry,code+b'\xc3')
 frame=struct.pack('<6I',STOP,right,0x23456789,0x3456789a,0x456789ab,0x56789abc)
 cpu.mem_write(STACK,frame);cpu.reg_write(UC_X86_REG_ESP,STACK)
 regs=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
 want={r:0xabc00000+i for i,r in enumerate(regs)}
 if kind=='begin':
  want[UC_X86_REG_EDX]=left
 elif kind=='word_guard':want[UC_X86_REG_ECX]=left
 else:want[UC_X86_REG_EBP]=left
 for r,value in want.items():cpu.reg_write(r,value)
 counter=DS+DATA_OFFSETS['_ripple_frame']
 cpu.mem_write(counter-4,struct.pack('<3I',0x10203040,frame_count,0x50607080))
 plane=DS+DATA_OFFSETS['_ripple_buffer'];cpu.mem_write(plane-1,b'\x5a'*17162)
 target=0x2edae if kind=='word_guard' else 0x2ed8a
 def reached(machine,address,size,user):
  if address==target:machine.emu_stop()
 if kind in ('word_guard','row_guard'):cpu.hook_add(UC_HOOK_CODE,reached)
 cpu.emu_start(entry,STOP,count=80)
 signed=lambda value:value if value<0x80000000 else value-0x100000000
 branch=(kind=='word_guard' and signed(left)<signed(right)) or (kind=='row_guard' and left<128)
 assert cpu.reg_read(UC_X86_REG_EIP)==(target if branch else STOP)
 assert cpu.reg_read(UC_X86_REG_ESP)==STACK+(0 if branch else 4)
 if kind=='begin':want.update({UC_X86_REG_EAX:plane+133,UC_X86_REG_ESI:left})
 if kind=='increment':want[UC_X86_REG_EBP]=left+1
 assert all(cpu.reg_read(r)==value for r,value in want.items())
 assert cpu.mem_read(STACK,len(frame))==frame
 assert cpu.mem_read(plane-1,17162)==b'\x5a'*17162
 expected=(frame_count+(kind=='row_guard' and not branch))&0xffffffff
 assert cpu.mem_read(counter-4,12)==struct.pack('<3I',0x10203040,expected,0x50607080)

control_count=0
for left in (0x300000,0x300001,0x300003,0x303fff):
 control('begin',left=left);control_count+=1
for left in (0,1,126,127):
 control('increment',left=left);control_count+=1
for row in (0,1,126,127,128):
 for frame_count in (0,0x7fffffff,0xffffffff):
  control('row_guard',left=row,frame_count=frame_count);control_count+=1
for left,right in ((0,0),(1,2),(2,1),(0x80000000,0),(0x7fffffff,0xffffffff),
                   (0xffffffff,0x80000000),(DS+0x633a1,DS+0x63421),
                   (DS+0x63421,DS+0x63421),(DS+0x63425,DS+0x63421)):
 control('word_guard',left=left,right=right);control_count+=1
result=dict(status='PASS',row_cases=128,store_cases=count,control_cases=control_count,
            mutation_controls=2,native_bytes=75,le_sites=3)
a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
