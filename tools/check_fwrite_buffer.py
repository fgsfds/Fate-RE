"""Check fwrite's buffer limit, register handoff and intrinsic copy."""
import argparse
from pathlib import Path
from verify_stream_items import FWRITE
from struct import pack
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EIP, UC_X86_REG_EFLAGS, UC_X86_REG_DS, UC_X86_REG_ES,
    UC_X86_REG_SS, UC_X86_REG_GDTR,
)
from check_fwrite_advance import subtraction_flags

BASE, START, STOP, COPY_END = 0x60944, 0x60a08, 0x60a23, 0x60a39
STACK, STREAM, SOURCE, BUFFER = 0x3ff000, 0x310000, 0x320010, 0x330010
MASK = 0xffffffff


def exercise(body, copy, buffered, capacity, remaining):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0,0x400000)
    cpu.mem_write(0x1000,pack('<QQQQ',0,0x00cf9a000000ffff,0x00cf92000000ffff,0x00cf92100000ffff))
    cpu.reg_write(UC_X86_REG_GDTR,(0,0x1000,31,0))
    cpu.reg_write(UC_X86_REG_DS,0x10)
    cpu.reg_write(UC_X86_REG_SS,0x10)
    cpu.reg_write(UC_X86_REG_ES,0x18)
    cpu.mem_write(START,body+copy)
    stream=pack('<6I',BUFFER,buffered,BUFFER,0xabcd4242,7,capacity)
    frame=pack('<6I',3,SOURCE,0x30,17,remaining,0x778899aa)
    cpu.mem_write(STREAM-8,b'leftleft'+stream+b'edgeedge')
    cpu.mem_write(STACK-128,b'\x93'*192)
    cpu.mem_write(STACK,frame)
    payload=bytes((i*31+17)&255 for i in range(1024))
    before=bytes((i*17+93)&255 for i in range(1024))
    cpu.mem_write(SOURCE-8,b'leftleft'+payload+b'edgeedge')
    cpu.mem_write(BUFFER-8,b'leftleft'+before+b'edgeedge')
    free=(capacity-buffered)&MASK
    chunk=min(free,remaining)
    for reg,value in ((UC_X86_REG_EAX,free),(UC_X86_REG_EBX,0xaabbccdd),
                      (UC_X86_REG_ECX,0x13572468),(UC_X86_REG_EDX,0x24681357),
                      (UC_X86_REG_ESI,0x1234abcd),(UC_X86_REG_EDI,0x5678dcba),
                      (UC_X86_REG_EBP,STREAM),(UC_X86_REG_ESP,STACK)):
        cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_EFLAGS,0xad7)
    writes=[]
    cpu.hook_add(UC_HOOK_MEM_WRITE,lambda _m,_a,address,size,value,_d:writes.append((address,size,value)))
    cpu.emu_start(START,STOP,count=20)
    assert cpu.reg_read(UC_X86_REG_EIP)==STOP
    assert writes==[(STACK+20,4,free)]+([(STACK+20,4,remaining)] if free>remaining else [])
    assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==subtraction_flags(free,remaining,(free-remaining)&MASK)
    assert tuple(cpu.reg_read(reg) for reg in (UC_X86_REG_EAX,UC_X86_REG_ECX,UC_X86_REG_ESI,UC_X86_REG_EDI))==(free,chunk,SOURCE,BUFFER)
    assert cpu.mem_read(STACK,24)==frame[:20]+pack('<I',chunk)
    if chunk<=1024:
        cpu.emu_start(STOP,COPY_END,count=chunk+40)
        assert cpu.reg_read(UC_X86_REG_EIP)==COPY_END
        assert tuple(cpu.reg_read(reg) for reg in (UC_X86_REG_EAX,UC_X86_REG_ECX,UC_X86_REG_ESI,UC_X86_REG_EDI))==(chunk,0,SOURCE+chunk,BUFFER)
        assert cpu.mem_read(BUFFER-8,1040)==b'leftleft'+payload[:chunk]+before[chunk:]+b'edgeedge'
    else:
        assert cpu.mem_read(BUFFER-8,1040)==b'leftleft'+before+b'edgeedge'
    assert tuple(cpu.reg_read(reg) for reg in (UC_X86_REG_EBX,UC_X86_REG_EDX,UC_X86_REG_EBP,UC_X86_REG_ESP))==(0xaabbccdd,0x24681357,STREAM,STACK)
    assert cpu.reg_read(UC_X86_REG_DS)==cpu.reg_read(UC_X86_REG_SS)==0x10
    assert cpu.reg_read(UC_X86_REG_ES)==0x18
    assert cpu.mem_read(STREAM-8,40)==b'leftleft'+stream+b'edgeedge'
    assert cpu.mem_read(SOURCE-8,1040)==b'leftleft'+payload+b'edgeedge'
    assert cpu.mem_read(STACK,24)==frame[:20]+pack('<I',chunk)
    assert cpu.mem_read(STACK+24,40)==b'\x93'*40


def check(image, obj):
    body = FWRITE.bind(image, obj)
    original = image[FWRITE.raw + 0xc4:FWRITE.raw + 0xdf]
    code = body[0xc4:0xdf]
    copies, mutants = FWRITE.check_copy(image, obj, body)
    copy = body[0xdf:0xf5]
    counts=((0,0,0),(0,1,0),(0,1,1),(0,1,2),(5,8,1),(5,8,3),(5,8,4),
            (17,128,0),(17,128,1),(17,128,3),(17,128,4),(17,128,110),
            (17,128,111),(17,128,112),(0,511,512),(0,512,511),(0,512,512),
            (0,512,513),(0,513,512),(0,1024,1024),(128,128,100),
            (0,0x80000000,0x7fffffff),(0,0x7fffffff,0x80000000),
            (0xffffffff,0,3),(0x80000000,0,17),(2,1,4))
    for case in counts:
        exercise(original, image[FWRITE.raw + 0xdf:FWRITE.raw + 0xf5], *case)
        exercise(code, copy, *case)
    print(f'PASS: 27 exact fwrite buffer bytes, {len(counts)} original/C cases, {copies} segmented copies, {mutants} mutations rejected')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('object',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.object.read_bytes())
