"""Check whole-object coverage, branch behavior, saved registers and rebasing."""
import argparse,json,struct
from pathlib import Path
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from check_ripple_texture import exercise
from check_ripple_stack import mutate_public_byte
import verify_c_leaf as v
from ripple_fixture import BASE,PUBLIC,RAW,SIZE,Ripple

STACK,STOP=0x3ff000,0x3fff00
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
      UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
# Branch address, operation and target derived from the original loop behavior.
EDGES=((0x2eb80,'jump',0x2ebc5),(0x2ebca,'spawn',0x2eb82),
       (0x2ebd5,'jump',0x2ecb2),(0x2ec1a,'jump',0x2ec5f),
       (0x2ec61,'sample',0x2ec1c),(0x2ecc6,'jump',0x2ece9),
       (0x2ecef,'row',0x2ecc8),(0x2ed1b,'jump',0x2ed4c),
       (0x2ed52,'row',0x2ed1d),(0x2ed85,'jump',0x2ee92),
       (0x2eda9,'jump',0x2ee87))

def edge_case(body,address,branch,kind,target,value):
 prefix_size=5 if kind=='spawn' else 2 if kind=='sample' else 6 if kind=='row' else 0
 entry=address-prefix_size;prefix=body[entry-BASE:address-BASE]
 cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000)
 cpu.mem_write(entry,prefix+branch)
 frame=struct.pack('<6I',value&0xffffffff,0x12345678,0x23456789,0x3456789a,0x456789ab,0x56789abc)
 cpu.mem_write(STACK,frame);cpu.reg_write(UC_X86_REG_ESP,STACK)
 want={reg:0xabc00000+i for i,reg in enumerate(REGS)}
 if kind=='sample':want[UC_X86_REG_ESI]=value&0xffffffff
 if kind=='row':want[UC_X86_REG_EBP]=value
 for reg,bits in want.items():cpu.reg_write(reg,bits)
 end=address+len(branch)
 def stop(machine,pc,size,user):
  if pc in (target,end):machine.emu_stop()
 cpu.hook_add(UC_HOOK_CODE,stop);cpu.reg_write(UC_X86_REG_EFLAGS,0x8d7)
 cpu.emu_start(entry,STOP,count=20)
 taken=kind=='jump' or (value>=0 if kind in ('sample','spawn') else value<128)
 assert cpu.reg_read(UC_X86_REG_EIP)==(target if taken else end),(kind,value)
 assert cpu.reg_read(UC_X86_REG_ESP)==STACK
 if kind=='spawn':want[UC_X86_REG_ECX]=value&0xffffffff
 assert all(cpu.reg_read(reg)==bits for reg,bits in want.items())
 assert cpu.mem_read(STACK,len(frame))==frame
 if kind!='jump':
  flags=cpu.reg_read(UC_X86_REG_EFLAGS)
  assert (bool(flags&0x80)!=bool(flags&0x800))==(value<(128 if kind=='row' else 0))

def saved_case(entry,code,restore):
 cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(entry,code)
 want={reg:0xabc00000+i for i,reg in enumerate(REGS)}
 for reg,bits in want.items():cpu.reg_write(reg,bits)
 saved=(UC_X86_REG_EBP,UC_X86_REG_EDI,UC_X86_REG_ESI,UC_X86_REG_EDX,UC_X86_REG_ECX,UC_X86_REG_EBX)
 before=bytearray(b'\xa7'*64)
 if restore:
  for i,reg in enumerate(saved):want[reg]=0x12340000+i
  struct.pack_into('<6I',before,32,*(want[reg] for reg in saved))
 cpu.mem_write(STACK-32,bytes(before));cpu.reg_write(UC_X86_REG_ESP,STACK)
 cpu.reg_write(UC_X86_REG_EFLAGS,0x8d7)
 if not restore:struct.pack_into('<6I',before,8,*(want[reg] for reg in saved))
 cpu.emu_start(entry,entry+len(code),count=10)
 assert cpu.reg_read(UC_X86_REG_ESP)==STACK+(24 if restore else -24)
 assert all(cpu.reg_read(reg)==bits for reg,bits in want.items())
 assert cpu.mem_read(STACK-32,len(before))==bytes(before)
 assert cpu.reg_read(UC_X86_REG_EFLAGS)==0x8d7

def rename_external(blob,old,new):
 assert len(old)==len(new);out=bytearray(blob);cursor=0
 while cursor<len(blob):
  length=int.from_bytes(blob[cursor+1:cursor+3],'little');end=cursor+3+length
  if blob[cursor]==0x8c:
   pos=blob.find(old,cursor+3,end-1)
   if pos!=-1:
    out[pos:pos+len(old)]=new;out[end-1]=0;out[end-1]=(-sum(out[cursor:end]))&255
    return bytes(out)
  cursor=end
 raise AssertionError('Missing external symbol')

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--exe',type=Path,required=True);p.add_argument('--build',type=Path,required=True)
 p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 unit=Ripple(a.exe.read_bytes(),a.build)
 body=unit.loaded
 inventory=json.loads((Path(__file__).resolve().parent/'data/matching-routines.json').read_text())
 rows=[row for row in inventory['spans'] if int(row['raw_offset'],16)<RAW+SIZE
       and int(row['raw_offset'],16)+row['bytes']>RAW]
 assert len(rows)==1
 row=rows[0]
 assert (row['symbol'],row['object'],int(row['raw_offset'],16),row['bytes'],row['le_pointers'])==(
     PUBLIC,'ripflow.obj',RAW,SIZE,37)
 edge_cases=0
 for address,kind,target in EDGES:
  values=range(-1,4) if kind=='spawn' else range(-1,128) if kind=='sample' else range(129) if kind=='row' else (0,)
  offset=address-BASE
  width=5 if body[offset]==0xe9 else 2
  branch=body[offset:offset+width]
  for value in values:edge_case(body,address,branch,kind,target,value);edge_cases+=1
 saved_case(BASE,body[:6],False);saved_case(BASE+848,body[848:854],True)
 # Relocate the entire object while keeping the RNG at its usual address.
 # Poison the old entry so the second run cannot silently fall back to it.
 alt=0x330000
 relocated=unit.relocate(alt)
 memory=bytearray(unit.memory)
 memory[BASE:BASE+SIZE]=bytes([0xcc])*SIZE
 for count in (0,1,4,28,29,30,31,32):
  for seed in range(4):
   exercise(unit.memory,count,seed)
   exercise(bytes(memory),count,seed,body=relocated,entry=alt)
 def rejected(blob,message='context'):
  try:v.bind_leaf_details(blob,PUBLIC,v.DATA_OFFSETS,address=BASE,functions=v.FUNCTION_ADDRESSES)
  except ValueError as exc:assert message in str(exc).lower(),str(exc)
  else:raise AssertionError('Invalid ripple object escaped')
 # Change the entry, a local branch, both RNG operands and the return.
 for offset in (0,42,44,70,SIZE-1):
  rejected(mutate_public_byte(unit.blob,PUBLIC,offset))
 rejected(rename_external(unit.blob,b'_ripple_count',b'_ripple_frame'),message='fixup')
 result=dict(status='PASS',selected_spans=len(rows),whole_routine_c_bytes=SIZE,
             edge_cases=edge_cases,saved_register_cases=2,rebased_cases=32,
             production_cases=32,mutation_controls=6,selected_le_sites=len(unit.refs))
 a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))

if __name__=='__main__':main()
