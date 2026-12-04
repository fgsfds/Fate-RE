"""Check fwrite item results, status restoration and the shared real return."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EIP, UC_X86_REG_EFLAGS,
)
from check_runtime_copy_interiors import mutate_code
from check_fwrite_header import mutate_private_external
from le_fixups import read_le_fixups
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, FWRITE_RETURN_PARTS,
                           bind_leaf_details, verify_leaf_relocations)

BASE,START,EPILOGUE = 0x60944,0x60b01,0x60b24
STACK,STREAM,SENTINEL=0x3ff000,0x310000,0x2000
MASK=0xffffffff


def exercise(code,size,written,flags,saved,early=False):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0,0x400000)
    cpu.mem_write(START,code)
    stream=pack('<6I',0x330000,7,0x330000,flags,7,128)
    frame=pack('<10I',size,0x320000,saved,written,11,5,
               0x1733abcd,0x2844bcde,0x3955cdef,SENTINEL)
    cpu.mem_write(STREAM-8,b'leftleft'+stream+b'edgeedge')
    cpu.mem_write(STACK-16,b'leftleftedgeedge'+frame+b'leftleftedgeedge')
    for reg,value in ((UC_X86_REG_EAX,0x12345678),(UC_X86_REG_EBX,0xaabbccdd),
                      (UC_X86_REG_ECX,0x13572468),(UC_X86_REG_EDX,0x24681357),
                      (UC_X86_REG_ESI,0x5678dcba),(UC_X86_REG_EDI,0x9876abcd),
                      (UC_X86_REG_EBP,STREAM),(UC_X86_REG_ESP,STACK)):
        cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_EFLAGS,0xad7)
    cpu.emu_start(EPILOGUE if early else START,SENTINEL,count=40)
    assert cpu.reg_read(UC_X86_REG_EIP)==SENTINEL
    assert tuple(cpu.reg_read(reg) for reg in (UC_X86_REG_EBX,UC_X86_REG_EBP,UC_X86_REG_EDI,UC_X86_REG_ESI,UC_X86_REG_ESP))==(0xaabbccdd,0x1733abcd,0x2844bcde,0x3955cdef,STACK+40)
    if early:
        expected_frame,expected_flags=frame,flags
        assert tuple(cpu.reg_read(reg) for reg in (UC_X86_REG_EAX,UC_X86_REG_EDX,UC_X86_REG_ECX))==(0x12345678,0x24681357,0x13572468)
    else:
        count=0 if flags&0x20 else written
        assert cpu.reg_read(UC_X86_REG_EAX)==count//size
        assert cpu.reg_read(UC_X86_REG_EDX)==count%size
        assert cpu.reg_read(UC_X86_REG_ECX)==(0 if flags&0x20 else 0x13572468)
        expected_frame=frame[:12]+pack('<I',count)+frame[16:]
        expected_flags=flags|saved
    assert cpu.mem_read(STREAM-8,40)==b'leftleft'+stream[:12]+pack('<I',expected_flags)+stream[16:]+b'edgeedge'
    assert cpu.mem_read(STACK-16,72)==b'leftleftedgeedge'+expected_frame+b'leftleftedgeedge'
    # ADD ESP,24 defines the arithmetic flags; POP/RET do not change them.
    result=STACK+24
    arithmetic=(int(result>MASK)|(int((result&255).bit_count()%2==0)<<2)
                |(int(bool((STACK^24^result)&0x10))<<4)|(int((result&MASK)==0)<<6)
                |(int(bool(result&0x80000000))<<7)
                |(int(bool((~(STACK^24)&(STACK^result))&0x80000000))<<11))
    assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==arithmetic


def check(image,obj):
    code,covered=bytearray(42),set()
    pointers=read_le_fixups(image)['pointers']
    for symbol,(a,b,at) in FWRITE_RETURN_PARTS.items():
        part,refs=bind_leaf_details(obj,symbol,DATA_OFFSETS,address=BASE+at,functions=FUNCTION_ADDRESSES)
        assert len(part)==b-a and part==image[0x85f44+at:0x85f44+at+len(part)] and not refs
        verify_leaf_relocations(part,refs,pointers,BASE+at)
        sites=set(range(at-0x1bd,at-0x1bd+len(part)))
        assert not sites&covered
        covered.update(sites)
        code[at-0x1bd:at-0x1bd+len(part)]=part
    assert covered==set(range(42))
    original=image[0x86101:0x8612b]
    assert code==original
    cases=tuple(product((1,3,512,0x80000000),(0,1,7,255,512,0x80000000,0xffffffff),
                        (0xabcd4242,0xabcd4252,0xabcd4262),(0,0x10,0x20,0x30)))
    for size,written,flags,saved in cases:
        for body in (original,bytes(code)):
            exercise(body,size,written,flags,saved)
    for body in (original,bytes(code)):
        exercise(body,0,19,0xabcd4262,0x30,early=True)
    for corrupt in (mutate_code(obj,0,0x52),mutate_code(obj,490,0xcb),mutate_private_external(obj)):
        try:
            bind_leaf_details(corrupt,'fwrite_result_status_',DATA_OFFSETS,address=START,functions=FUNCTION_ADDRESSES)
        except ValueError as error:
            assert str(error) in ('Compiler private context digest differs','Compiler context fixup records differ'),str(error)
        else:
            raise AssertionError('Private context mutation accepted')
    print(f'PASS:42 exact bytes, typed LE checked,{len(cases)} original/C result cases,shared zero-size bypass,3 context negatives')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('object',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.object.read_bytes())
