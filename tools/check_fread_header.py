"""Check fread permission/request entry and its original shared real return."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EIP, UC_X86_REG_EFLAGS,
)
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, parsed_leaf_object, verify_leaf_relocations,
)
from verify_c_suite import verify_group_layout

BASE,RAW,END,EPILOGUE=0x60638,0x85c38,0x60670,0x607fb
STACK,STREAM,SOURCE,BUFFER,RETURN=0x3ff000,0x380000,0x320010,0x330010,0x2000
ERRNO=FUNCTION_ADDRESSES['set_errno_']
MASK=0xffffffff
SAVED_SI,SAVED_DI,SAVED_BP=0xaabb1122,0xaabb2233,0xaabb3344


def exercise(code,epilogue,size,count,low,buffer):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0,0x400000)
    cpu.mem_write(BASE,code)
    cpu.mem_write(EPILOGUE,epilogue)
    cpu.mem_write(ERRNO,b'\xc3')
    cpu.mem_write(STACK-128,b'\x93'*168)
    cpu.mem_write(STACK,pack('<I',RETURN))
    flags=0x11223300|low
    stream=pack('<6I',BUFFER,5,buffer,flags,7,128)
    cpu.mem_write(STREAM-8,b'leftleft'+stream+b'edgeedge')
    payload=bytes(range(64))
    cpu.mem_write(SOURCE-8,b'leftleft'+payload+b'edgeedge')
    for reg,value in ((UC_X86_REG_EAX,SOURCE),(UC_X86_REG_EDX,size),
                      (UC_X86_REG_EBX,count),(UC_X86_REG_ECX,STREAM),
                      (UC_X86_REG_ESI,SAVED_SI),(UC_X86_REG_EDI,SAVED_DI),
                      (UC_X86_REG_EBP,SAVED_BP),(UC_X86_REG_ESP,STACK)):
        cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_EFLAGS,0xad7)
    events=[]
    def called(machine,address,_size,_data):
        if address!=ERRNO:return
        assert machine.reg_read(UC_X86_REG_EAX)==4
        assert machine.reg_read(UC_X86_REG_ESP)==STACK-32
        assert machine.mem_read(STACK-32,4)==pack('<I',BASE+0x1a)
        assert machine.mem_read(STREAM,len(stream))==stream
        events.append(4)
        machine.reg_write(UC_X86_REG_EAX,0xdeadbeef)
        machine.reg_write(UC_X86_REG_EFLAGS,0x202)
    cpu.hook_add(UC_HOOK_CODE,called)
    requested=size*count&MASK
    readable=bool(low&1)
    expected_stop=END if readable and requested else RETURN
    cpu.emu_start(BASE,expected_stop,count=80)
    assert cpu.reg_read(UC_X86_REG_EIP)==expected_stop
    assert events==([] if readable else [4])
    expected_flags=flags if readable else flags|0x20
    assert cpu.mem_read(STREAM-8,40)==b'leftleft'+stream[:12]+pack('<I',expected_flags)+stream[16:]+b'edgeedge'
    assert cpu.mem_read(SOURCE-8,80)==b'leftleft'+payload+b'edgeedge'
    assert cpu.mem_read(STACK-28,32)==pack('<8I',size,SOURCE,0x93939393,0x93939393,SAVED_BP,SAVED_DI,SAVED_SI,RETURN)
    assert cpu.mem_read(STACK-128,92)==b'\x93'*92
    assert cpu.mem_read(STACK+4,36)==b'\x93'*36
    assert cpu.reg_read(UC_X86_REG_ECX)==STREAM
    expected_edx=size if readable else (size&0xffff00ff)|((low|0x20)<<8)
    assert cpu.reg_read(UC_X86_REG_EDX)==expected_edx
    assert cpu.reg_read(UC_X86_REG_EBX)==(requested if readable else count)
    assert cpu.reg_read(UC_X86_REG_ESI)==SAVED_SI and cpu.reg_read(UC_X86_REG_EDI)==SAVED_DI
    if expected_stop==END:
        assert cpu.reg_read(UC_X86_REG_EAX)==SOURCE
        assert cpu.reg_read(UC_X86_REG_ESP)==STACK-28 and cpu.reg_read(UC_X86_REG_EBP)==STREAM
        expected_arithmetic=(int((requested&255).bit_count()%2==0)<<2)|(int(bool(requested&0x80000000))<<7)
        assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8c5==expected_arithmetic
    else:
        assert cpu.reg_read(UC_X86_REG_EAX)==0
        assert cpu.reg_read(UC_X86_REG_ESP)==STACK+4 and cpu.reg_read(UC_X86_REG_EBP)==SAVED_BP
        assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==0  # ADD ESP,16; low result byte F4 has odd parity.


SIZE = 458
CALLS = (
    (22, 'set_errno_'), (65, 'allocate_stream_buffer_'), (238, 'read_descriptor_raw_'),
    (307, 'fill_buffer_'), (339, 'fill_buffer_'), (384, 'fill_buffer_'),
)


def bind_fread(image, obj):
    """Check one complete compiler segment, including every direct call."""
    verify_group_layout(obj, SIZE, [('fread_', 0)])
    segments, _, externals, groups, fixups = parsed_leaf_object(obj)
    if groups or any(f.segment != 1 or f.width != 4 or f.location != 9 or
                     not f.relative or f.frame != (5, None) or f.target[0] != 2 or
                     not 0 < f.target[1] < len(externals) or f.displacement for f in fixups):
        raise ValueError('Unexpected fread fixup kind')
    if tuple((f.offset, externals[f.target[1]]) for f in fixups) != CALLS:
        raise ValueError('Changed fread call sites')
    if any(segments[1]['data'][site:site+4] != bytes(4) for site, _ in CALLS):
        raise ValueError('Changed fread code')
    code, refs = bind_leaf_details(obj, 'fread_', DATA_OFFSETS, address=BASE,
                                   functions=FUNCTION_ADDRESSES)
    if refs or len(code) != SIZE or code != image[RAW:RAW+SIZE]:
        raise ValueError('Changed fread code')
    verify_leaf_relocations(code, refs, read_le_fixups(image)['pointers'], BASE)
    return code


def check(image,obj):
    body = bind_fread(image, obj)
    code = body[:56]
    original = image[RAW:RAW+56]
    epilogue = body[EPILOGUE-BASE:]
    assert epilogue==bytes.fromhex('83c4105d5f5ec3')
    pairs=((0,0),(0,7),(7,0),(1,1),(2,3),(0x80000000,2),
           (0xffffffff,0xffffffff),(0x10000,0x10000),(0x80000001,1))
    cases=tuple(product(pairs,(0,1,2,0x10,0x11,0x20,0x21,0x40,0x41,0xff),(0,BUFFER)))
    for (size,count),low,buffer in cases:
        for body in (original,code):exercise(body,epilogue,size,count,low,buffer)
    print(f'PASS: 56 entry bytes, {len(cases)} original/C fread entries with shared RET, errno modeled')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('object',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.object.read_bytes())
