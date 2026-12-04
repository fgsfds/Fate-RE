"""Verify actual compiler helper calls and every placed late-motion field site."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
from struct import pack,pack_into
import sys

from bind_board_late_fields import DATA,MODEL,SECTIONS,verify_context,bind_section
from verify_c_leaf import bind_leaf_details,verify_leaf_relocations,TARGET_SHA256
from le_fixups import read_le_fixups,pointer_range
DATA_BIAS,ENTRY=0x80000,0x2a56e
PREDICATES={'late_original_speed_negative','late_original_speed_positive'}
def checksum(data):return sha256(data).hexdigest()
from check_start_hook import image
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,
    UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_EIP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS,
)

FRAME,PRIVATE,CALLER=0x3fe100,0x3fe400,0x3fe500
FRAME_SIZE,GUARD=0x2c,16
SECTORS=DATA_BIAS+0x27c3a0
MASK=0xffffffff
ARITHMETIC=0x8d5
REG=dict(eax=UC_X86_REG_EAX,ebx=UC_X86_REG_EBX,ecx=UC_X86_REG_ECX,edx=UC_X86_REG_EDX,
         esi=UC_X86_REG_ESI,edi=UC_X86_REG_EDI,ebp=UC_X86_REG_EBP,esp=UC_X86_REG_ESP,
         flags=UC_X86_REG_EFLAGS)
INITIAL=dict(eax=0xdeaf1387,ebx=0x4574e2a1,ecx=0x31685adb,edx=0xd81cb0c3,esi=0xafed10b1,
             edi=0x099743e1,ebp=0xa1befd25)
FIELDS=(0x04,0x08,0x0c,0x10,0x14,0x18,0x1c,0x20,0x24,0x28)
READS={
    'late_read_sector_esi':(0x18,'esi',2),
    'late_read_phase_ecx':(0x0c,'ecx',4),
    'late_read_player_ecx':(0x24,'ecx',4),
    'late_read_phase_ebx':(0x0c,'ebx',4),
}
CMPS={'late_original_speed_negative':('eax',lambda n:n<0),
      'late_original_speed_positive':('ebx',lambda n:n>0)}
GETTER='late_fill_sector_width'
ROWS=(
    dict(raw=0,left=0xffffffff,right=1,ebx=0x9f008f12,sector=0,count=0),
    dict(raw=1,left=0x7fffffff,right=1,ebx=0x00100009,sector=1,count=1),
    dict(raw=0x7fff,left=0x80000000,right=0x80000000,ebx=0x01000000,sector=178,count=3),
    dict(raw=0x67898000,left=0xf,right=1,ebx=0xff000000,sector=511,count=16),
    dict(raw=0x80000000,left=0x7ffffffe,right=2,ebx=0x00800000,sector=1022,count=5),
    dict(raw=0xffffffff,left=1,right=1,ebx=0xffffffff,sector=1023,count=31),
    dict(raw=0x87aa7efe,left=0x34343200,right=0x9911aadd,ebx=0x01ab3400,sector=10,count=8192),
)


def fix(code,refs):
    loaded=bytearray(code)
    for at,value in refs.items():
        pack_into('<I',loaded,int(at),value)
    return bytes(loaded)


def msb_s32(value):
    return int.from_bytes(pack('<I',value),'little',signed=True)


def arithmetic_flags(left,right,result,flags,subtract=False):
    flags&=~ARITHMETIC
    if (subtract and left<right) or (not subtract and left+right>MASK):
        flags|=1
    if (result&255).bit_count()%2==0:
        flags|=4
    if (left^right^result)&0x10:
        flags|=0x10
    if result==0:
        flags|=0x40
    if result&0x80000000:
        flags|=0x80
    sign_relation=(left^right) if subtract else ~(left^right)
    if sign_relation&(left^result)&0x80000000:
        flags|=0x800
    return flags


def replay(memory,symbol,code,address,index,private=False,full_exact=True):
    vector=ROWS[index]
    machine=Uc(UC_ARCH_X86,UC_MODE_32)
    machine.mem_map(0,len(memory))
    machine.mem_write(0,memory)
    machine.mem_write(address,code)
    frame=bytearray(b'\xb6'*(FRAME_SIZE+2*GUARD))
    pack_into('<I',frame,GUARD,0x2f52a1b3)
    for at in FIELDS:
        pack_into('<I',frame,GUARD+at,(0x148cfa79+(at<<21)+at*19)&MASK)
    at=READS[symbol][0] if symbol in READS else 0x0c
    pack_into('<I',frame,GUARD+at,vector['raw'])
    machine.mem_write(FRAME-GUARD,bytes(frame))
    sectors=bytearray(b'\xdb'*(40*1024+2*GUARD))
    for i in range(1024):
        pack_into('<h',sectors,GUARD+40*i+2,(i*7)%512)
    pack_into('<h',sectors,GUARD+40*vector['sector']+2,vector['count'])
    machine.mem_write(SECTORS-GUARD,bytes(sectors))

    state=dict(INITIAL,esp=FRAME,flags=0x8d6|(index&1))
    state['ebx']=vector['ebx']
    state['edx']=vector['left']
    state['esi']=vector['right'] if symbol!=GETTER else 0xaa401dc3^(index<<19)
    if symbol==GETTER:
        state['eax']=5*vector['sector']
    start,stop=address,address+len(code)
    if private:
        assert address==PRIVATE
        state['esp']=FRAME+4
        start,stop=CALLER,CALLER+5
        machine.mem_write(CALLER,b'\xe8'+pack('<i',address-stop))
        pack_into('<I',frame,GUARD,stop)
    for name,value in state.items():
        machine.reg_write(REG[name],value)

    expected=state.copy()
    ignore_flags=0
    if symbol in READS:
        field,destination,width=READS[symbol]
        data=frame[GUARD+field:GUARD+field+width]
        expected[destination]=int.from_bytes(data,'little',signed=(width==2))&MASK
    elif symbol in CMPS:
        result,predicate=CMPS[symbol]
        if private:
            expected[result]=int(predicate(msb_s32(vector['raw'])))
            ignore_flags=MASK
        else:
            value=vector['raw']
            expected['flags']=arithmetic_flags(value,0,value,state['flags'],True)
    elif symbol=='late_add_wall_width':
        expected['edx']=(state['edx']+state['esi'])&MASK
        expected['flags']=arithmetic_flags(state['edx'],state['esi'],expected['edx'],state['flags'])
    elif symbol=='late_group_row_size':
        initial=state['ebx']
        shifted=expected['ebx']=(initial<<8)&MASK
        expected['flags']=arithmetic_flags(0,0,shifted,state['flags'])&~1
        expected['flags']|=(initial>>24)&1
        # A multi-bit SHL leaves AF and OF unspecified.
        ignore_flags=0x810
    elif symbol=='late_save_player_sector':
        pack_into('<I',frame,GUARD+8,state['eax'])
    else:
        assert symbol==GETTER
        expected['esi']=(state['esi']&0xffff0000)|vector['count']
        if private and not full_exact:
            ignore_flags=MASK

    machine.emu_start(start,stop,count=24)
    assert machine.reg_read(UC_X86_REG_EIP)==stop
    observed={name:machine.reg_read(reg) for name,reg in REG.items()}
    assert all(observed[reg]==value for reg,value in expected.items() if reg!='flags'),(
        symbol,private,index,expected,observed)
    assert (expected['flags']^observed['flags'])&~ignore_flags==0,(
        symbol,private,index,expected,observed)
    raw_frame=bytes(machine.mem_read(FRAME-GUARD,len(frame)))
    guard_start=GUARD if private and not full_exact and symbol==GETTER else 0
    assert raw_frame[guard_start:]==frame[guard_start:]
    assert machine.mem_read(SECTORS-GUARD,len(sectors))==sectors
    return dict(initial=state,final=observed,frame_sha256=checksum(raw_frame),
                sector_data_sha256=checksum(sectors),original_flag_mask=ignore_flags)


def main(exe,obj_path):
    ref=exe.read_bytes();assert checksum(ref)==TARGET_SHA256
    memory=image(ref);pointers=read_le_fixups(ref)['pointers'];obj=obj_path.read_bytes()
    verify_context(obj);private_runs={};total=0
    for alias,a,b,address in SECTIONS:
        symbol=next(name for _,start,name in reversed(MODEL['publics']) if start<=a)
        name=symbol[:-1]
        if name not in private_runs:
            private,fields=bind_leaf_details(obj,symbol,DATA,address=PRIVATE)
            private=fix(private,{at:v+DATA_BIAS for at,v in fields.items()})
            private_runs[name]=[replay(memory,name,private,PRIVATE,i,True,full_exact=True) for i in range(len(ROWS))]
        body,fields=bind_section(obj,alias,address,{})
        original=ref[address+0x25600:address+0x25600+len(body)]
        assert body==original
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={})
        actual=fix(original,pointer_range(pointers,address,len(body)))
        placed=fix(body,{at:v+DATA_BIAS for at,v in fields.items()})
        for i in range(len(ROWS)):
            assert replay(memory,name,actual,address,i)==replay(memory,name,placed,address,i)
            total+=1
    assert total==77 and len(private_runs)*len(ROWS)==70
    print('PASS:48 C bytes,1 DATA;77 placed oracle triples and70 private calls;full sector view,partial SI and signed speed results guarded')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
