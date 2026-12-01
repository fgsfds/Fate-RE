"""Check hinge frame/CMP operations and ordinary Boolean ABI results independently."""
import json
from struct import pack,pack_into
import sys

from bind_board_hinge_fields import MODEL,SECTIONS,verify_context,bind_section
from compare_exe import TARGET_SHA256
from hashlib import sha256
from pathlib import Path
from le_fixups import read_le_fixups
from verify_c_leaf import verify_leaf_relocations
import argparse
checksum=lambda b:sha256(b).hexdigest()
from check_start_hook import image
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
    UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_EIP,
    UC_X86_REG_ESP,UC_X86_REG_EFLAGS,
)

FRAME,PRIVATE,CALLER=0x3fe100,0x3fe400,0x3fe600
FRAME_SIZE,GUARD=0x2c,16
MASK=0xffffffff
FLAG_MASK=0x8d5
REG=dict(eax=UC_X86_REG_EAX,ebx=UC_X86_REG_EBX,ecx=UC_X86_REG_ECX,edx=UC_X86_REG_EDX,
         esi=UC_X86_REG_ESI,edi=UC_X86_REG_EDI,ebp=UC_X86_REG_EBP,esp=UC_X86_REG_ESP,
         flags=UC_X86_REG_EFLAGS)
INITIAL=dict(eax=0xdeaf1387,ebx=0x4574e2a1,ecx=0x31685adb,edx=0xd81cb0c3,
             esi=0xafed10b1,edi=0x099743e1,ebp=0xa1befd25)
FIELDS=(
    (0x04,'rotation_x'),(0x08,'current_player_sector'),(0x0c,'phase_index'),
    (0x10,'collision_clear'),(0x14,'collision_retries'),(0x18,'sector_num'),
    (0x1c,'wall_stop'),(0x20,'saved_hinge_angle'),(0x24,'player'),(0x28,'wall_start'),
)
READS={'hinge_read_retries':(0x14,'edx'),'hinge_read_saved_angle':(0x20,'edx')}
STORES={
    'hinge_store_saved_angle':(0x20,'eax'),
    'hinge_store_idle_cursor':(0x0c,'edx'),
    'hinge_initialize_idle_cursor':(0x0c,None),
}
UPDATES={'hinge_advance_pass':(0x0c,1),'hinge_consume_retry':(0x14,-1)}
CMP={
    'hinge_pass_pending':(0x0c,12,lambda a,b:a<b),
    'hinge_collision_clear':(0x10,0,lambda a,b:a!=b),
    'hinge_retry_pending':(0x14,0,lambda a,b:a>b),
    'hinge_idle_cursor_pending':(0x0c,3,lambda a,b:a<=b),
}
INPUTS=(0,1,3,4,11,12,13,0x7fffffff,0x80000000,0xffffffff)


def s32(raw):
    return int.from_bytes(pack('<I',raw),'little',signed=True)


def arithmetic_flags(left,right,result,initial,subtract):
    flags=initial&~FLAG_MASK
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
    polarity=(left^right) if subtract else ~(left^right)
    if polarity&(left^result)&0x80000000:
        flags|=0x800
    return flags


def run(memory,name,code,address,index,private=False,entry_at=0):
    machine=Uc(UC_ARCH_X86,UC_MODE_32)
    machine.mem_map(0,len(memory))
    machine.mem_write(0,memory)
    machine.mem_write(address,code)
    guarded=bytearray(b'\xb9'*(2*GUARD+FRAME_SIZE))
    pack_into('<I',guarded,GUARD,0x8fcda121)
    for slot,label in FIELDS:
        pack_into('<I',guarded,GUARD+slot,(0x118756ab^slot*0x071105b1)&MASK)
    raw=INPUTS[index]
    tested=READS.get(name) or UPDATES.get(name) or CMP.get(name)
    if tested:
        pack_into('<I',guarded,GUARD+tested[0],raw)
    machine.mem_write(FRAME-GUARD,bytes(guarded))

    state=dict(INITIAL,esp=FRAME,flags=0x8d6|(index&1))
    state['eax']^=raw
    state['edx']^=raw
    start,stop=address,address+len(code)
    if private:
        assert address==PRIVATE
        state['esp']=FRAME+4
        start,stop=CALLER,CALLER+5
        machine.mem_write(CALLER,b'\xe8'+pack('<i',address+entry_at-stop))
        pack_into('<I',guarded,GUARD,stop)
    for register,value in state.items():
        machine.reg_write(REG[register],value)

    expected=state.copy()
    ignore_flags=(0x10 if name=='hinge_initial_pass' else 0)
    if name in READS:
        _,dst=READS[name]
        expected[dst]=raw
    elif name in STORES:
        slot,src=STORES[name]
        pack_into('<I',guarded,GUARD+slot,state[src] if src else 1)
    elif name in UPDATES:
        slot,delta=UPDATES[name]
        wrapped=(raw+delta)&MASK
        pack_into('<I',guarded,GUARD+slot,wrapped)
        expected['flags']=(arithmetic_flags(raw,1,wrapped,state['flags'],delta<0)&~1)|(state['flags']&1)
    elif name in CMP:
        _,threshold,predicate=CMP[name]
        if private:
            expected[{'hinge_pass_pending':'eax','hinge_collision_clear':'ebx','hinge_retry_pending':'ecx','hinge_idle_cursor_pending':'edx'}[name]]=int(predicate(s32(raw),threshold))
            ignore_flags=MASK
        else:
            expected['flags']=arithmetic_flags(raw,threshold,(raw-threshold)&MASK,state['flags'],True)
    else:
        assert name=='hinge_initial_pass'
        expected['eax']=0
        expected['flags']=(state['flags']&~FLAG_MASK)|0x44

    machine.emu_start(start,stop,count=16)
    assert machine.reg_read(UC_X86_REG_EIP)==stop,(name,index,private)
    observed={register:machine.reg_read(reg) for register,reg in REG.items()}
    assert all(observed[reg]==value for reg,value in expected.items() if reg!='flags'),(
        name,private,index,expected,observed)
    assert (expected['flags']^observed['flags'])&~ignore_flags==0,(
        name,private,index,expected,observed)
    actual_frame=bytes(machine.mem_read(FRAME-GUARD,len(guarded)))
    assert actual_frame==guarded,(name,index,private,actual_frame.hex(),guarded.hex())
    return dict(initial=state,after=observed,frame_sha256=checksum(actual_frame))



def main(exe,obj_path):
    reference=exe.read_bytes();assert checksum(reference)==TARGET_SHA256
    memory=image(reference);pointers=read_le_fixups(reference)['pointers']
    obj=obj_path.read_bytes();raw,fixups=verify_context(obj);assert not fixups
    private_runs={};triples=0
    for symbol,begin,end,address in SECTIONS:
        offset,name=next((offset,public[:-1]) for _,offset,public in reversed(MODEL['publics']) if offset<=begin)
        code,refs=bind_section(obj,symbol,address,{})
        assert not refs and code==reference[address+0x25600:address+0x25600+len(code)]
        verify_leaf_relocations(code,refs,pointers,address,code_bindings={})
        if name not in private_runs:
            private_runs[name]=[run(memory,name,raw,PRIVATE,index,True,offset) for index in range(len(INPUTS))]
        for index in range(len(INPUTS)):
            original_run=run(memory,name,code,address,index)
            placed=run(memory,name,code,address,index)
            assert original_run==placed
            triples+=1
    assert triples==130 and len(private_runs)*len(INPUTS)==120
    print('PASS:59 C field/CMP bytes;130 original/placed triples,120 private calls;all predicates return in declared registers and placed CMP flags match')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
