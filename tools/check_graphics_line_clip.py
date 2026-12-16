"""Compare graphics clipping against the original with real clipping helpers."""
import argparse
import hashlib
import random
import struct
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_WRITE
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
import verify_c_leaf as v

CODE = 0x100000
CONTEXT = 'aa3a73218d33bbbb08c745cdb25453882476704eb02ed9eb1e716242e6058340'


def bind_object(blob):
    segments, publics, names, _, fixes = v.parsed_leaf_object(blob)
    start = next(o for _, o, name in publics if name == 'reconstruct_graphics_line_clip_')
    code = bytearray(segments[1]['data'][start:])
    if len(code) != 333 or hashlib.sha256(code).hexdigest() != CONTEXT:
        raise ValueError('Graphics clipping context differs')
    for fix in fixes:
        if not start <= fix.offset < start + len(code):
            continue
        if fix.segment != 1 or fix.width != 4 or fix.target[0] != 2 or fix.displacement:
            raise ValueError('Unexpected graphics clipping relocation')
        name = names[fix.target[1]]
        target = (v.FUNCTION_ADDRESSES if fix.relative else v.DATA_OFFSETS)[name]
        value = (target - (CODE + fix.offset - start + 4)) & 0xffffffff if fix.relative else target
        code[fix.offset-start:fix.offset-start+4] = struct.pack('<I', value)
    return bytes(code)


STACK,STOP,POINTS=0x500800,0x3ff000,0x500100
ARGS=(r.UC_X86_REG_EAX,r.UC_X86_REG_EDX,r.UC_X86_REG_EBX,r.UC_X86_REG_ECX)
SAVED=(r.UC_X86_REG_ESI,r.UC_X86_REG_EDI,r.UC_X86_REG_EBP)
def run(image,code,entry,points,bounds):
 u=Uc(UC_ARCH_X86,UC_MODE_32); u.mem_map(0,0x600000)
 u.mem_write(0,image[0x25600:0x25600+0x80000]); u.mem_write(CODE,bytes(code))
 def put(a,fmt,*x): u.mem_write(a,struct.pack(fmt,*x))
 put(STACK,'<I',STOP)
 for i,(name,val) in enumerate(zip(('_clip_left','_clip_right','_clip_top','_clip_bottom'),bounds)):
  put(v.DATA_OFFSETS[name],'<h',val)
 put(v.DATA_OFFSETS['_graphics_error'],'<H',0)
 for i,val in enumerate(points):
  put(POINTS+4*i,'<h',val); u.reg_write(ARGS[i],POINTS+4*i)
 for reg,val in zip(SAVED,(0x12345678,0x87654321,0x11223344)): u.reg_write(reg,val)
 u.reg_write(r.UC_X86_REG_ESP,STACK)
 def write(_cpu,_access,a,size,_value,_user):
  err=v.DATA_OFFSETS['_graphics_error']
  if not (STACK-0x200<=a and a+size<=STACK+4 or POINTS<=a and a+size<=POINTS+16 or err<=a and a+size<=err+2):
   raise ValueError(f'unexpected write {a:x} {size}')
 u.hook_add(UC_HOOK_MEM_WRITE,write); u.emu_start(entry,STOP,count=3000)
 assert u.reg_read(r.UC_X86_REG_EIP)==STOP and u.reg_read(r.UC_X86_REG_ESP)==STACK+4
 assert tuple(u.reg_read(reg) for reg in SAVED)==(0x12345678,0x87654321,0x11223344)
 return (u.reg_read(r.UC_X86_REG_EAX)&65535,tuple(struct.unpack('<h',u.mem_read(POINTS+4*i,2))[0] for i in range(4)),
         bytes(u.mem_read(v.DATA_OFFSETS['_graphics_error'],2)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unknown reference executable')
    code = bind_object(args.object.read_bytes())
    rng=random.Random(119)
    cases=[(p,(-30,100,-20,80)) for p in ((0,0,10,10),(-100,0,200,0),(0,-100,0,200),
     (-100,-100,-50,-50),(100,80,100,80),(-30,-20,100,80))]
    for _ in range(1200):
     l,t=rng.randrange(-100,1),rng.randrange(-100,1)
     bounds=(l,l+rng.randrange(1,201),t,t+rng.randrange(1,201))
     cases.append((tuple(rng.randrange(-300,301) for _ in range(4)),bounds))
    for points,bounds in cases:
     a,b=run(image,code,0x7376b,points,bounds),run(image,code,CODE,points,bounds)
     assert a==b,(points,bounds,a,b)
    print('PASS:',len(cases),'actual graphics clipping comparisons')


if __name__ == '__main__':
    main()
