"""Verify native C NaN predicates inside the extended-operand comparator."""
import argparse
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random
from struct import pack
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import *
from le_fixups import read_le_fixups
from match_objects import read_object
from omf_fixups import read_fixups
from verify_c_leaf import (DATA_OFFSETS,FUNCTION_ADDRESSES,LEAF_CODE_SLICES,
    LEAF_SECTION_BRANCHES,bind_leaf_details,verify_leaf_relocations)
from compare_exe import TARGET_SHA256

ENTRY=0x6973a;RAW=0x8ed3a;SIZE=153;LEFT=0x80003;RIGHT=0x80031;STACK=0x80800;STOP=0x6a500
SLICES=(
    ('compare_nan_left_save_',1,6),
    ('compare_nan_left_gate_',0xb,0x12),
    ('compare_nan_right_exp_',0x18,0x1c),
    ('compare_nan_right_gate_',0x21,0x28),
    ('compare_nan_right_payload_',0x2a,0x2e),
)
PRESERVED={UC_X86_REG_EBX:0xa913b575,UC_X86_REG_ECX:0xdeafbeef,
    UC_X86_REG_EDX:RIGHT,UC_X86_REG_ESI:0x13ae5721,UC_X86_REG_EDI:0x5f779bf3,
    UC_X86_REG_EBP:0x778899aa}

def expected(left,right):
    def decode(value):
        low,high,sign_exponent=value
        magnitude=(sign_exponent&0x7fff,high,low)
        nan=magnitude[0]==0x7fff and bool(((high<<1)&0xffffffff)|low)
        return bool(sign_exponent&0x8000),magnitude,nan
    left_sign,left_mag,left_nan=decode(left);right_sign,right_mag,right_nan=decode(right)
    if left_nan or right_nan:return 2
    if left_sign!=right_sign:
        if not any(left_mag+right_mag):return 0
        return -1 if left_sign else 1
    order=(left_mag>right_mag)-(left_mag<right_mag)
    return -order if left_sign else order

def cases():
    structured=tuple(product((0,1),(0,1,0x80000000,0xffffffff),
        (0,1,0x3fff,0x7ffe,0x7fff,0x8000,0x8001,0xbfff,0xfffe,0xffff)))
    yield from product(structured,repeat=2)
    rng=Random(ENTRY)
    for _ in range(2000):
        yield tuple((rng.getrandbits(32),rng.getrandbits(32),rng.getrandbits(16)) for _ in range(2))

def machine(code,entry=ENTRY):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0x69000,0x3000);cpu.mem_map(0x80000,0x1000)
    cpu.mem_write(entry,code);return cpu

def execute(cpu,left,right,entry=ENTRY):
    values=(pack('<IIH',*left),pack('<IIH',*right));cpu.mem_write(LEFT,values[0]);cpu.mem_write(RIGHT,values[1])
    cpu.mem_write(STACK,pack('<I',STOP));saved=PRESERVED|{UC_X86_REG_EAX:LEFT,UC_X86_REG_ESP:STACK,UC_X86_REG_EFLAGS:0x202}
    for reg,value in saved.items():cpu.reg_write(reg,value)
    cpu.emu_start(entry,STOP,count=256)
    assert cpu.reg_read(UC_X86_REG_EIP)==STOP and cpu.reg_read(UC_X86_REG_ESP)==STACK+4
    assert all(cpu.reg_read(reg)==value for reg,value in PRESERVED.items())
    assert cpu.mem_read(LEFT,10)==values[0] and cpu.mem_read(RIGHT,10)==values[1]
    value=cpu.reg_read(UC_X86_REG_EAX);return value-(1<<32) if value>>31 else value

def compose(image,obj):
    assert sha256(image).hexdigest()==TARGET_SHA256
    segments,publics=read_object(obj);assert publics==[(1,0,'compare_nan_pair_')]
    public=bytes(segments[1]['data']);assert segments[1]['cls']=='CODE' and len(public)==58
    assert not read_fixups(obj)
    assert LEAF_SECTION_BRANCHES['compare_nan_pair_'][0:2]==(58,SIZE)
    pointers=read_le_fixups(image)['pointers'];original=image[RAW:RAW+SIZE];hybrid=bytearray(original);covered=set()
    sites=0
    for symbol,start,end in SLICES:
        body,refs=bind_leaf_details(obj,symbol,DATA_OFFSETS,address=ENTRY+start,
            functions=FUNCTION_ADDRESSES)
        verify_leaf_relocations(body,refs,pointers,ENTRY+start)
        lo,hi=LEAF_CODE_SLICES[symbol][1:3]
        assert len(body)==end-start==hi-lo
        assert body==image[RAW+start:RAW+end]
        assert not covered.intersection(range(start,end));covered.update(range(start,end))
        hybrid[start:end]=body;sites+=len(refs)
    assert len(covered)==27 and sites==0
    assert bytes(hybrid)==original,'Placed C NaN slices differ from FATE'
    assert not pointers.between(ENTRY,ENTRY+SIZE)
    return original,bytes(hybrid),public

def check(image,obj):
    original,hybrid,public=compose(image,obj)
    cpus=(machine(original),machine(hybrid),machine(public,ENTRY+1))
    for count,(left,right) in enumerate(cases(),1):
        want=expected(left,right)
        assert execute(cpus[0],left,right)==want,(count,left,right,'original')
        assert execute(cpus[1],left,right)==want,(count,left,right,'hybrid')
        assert execute(cpus[2],left,right,ENTRY+1)==(2 if want==2 else 0),(count,left,right,'C helper')
    print(f'PASS:27 native bytes in 5 slices, 0 LE; {count:,} input pairs across original, hybrid, and C helper; ABI and inputs preserved')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('executable',type=Path);p.add_argument('object',type=Path)
    a=p.parse_args();check(a.executable.read_bytes(),a.object.read_bytes())
