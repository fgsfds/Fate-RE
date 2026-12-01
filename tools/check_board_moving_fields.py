"""Check caller-cleaned moving-sector C frame helpers against independent state oracles."""
import json
from struct import pack, pack_into
import sys

from bind_board_moving_fields import MODEL,SECTIONS,verify_context,bind_section
from compare_exe import TARGET_SHA256
from hashlib import sha256
from pathlib import Path
from le_fixups import read_le_fixups
from verify_c_leaf import verify_leaf_relocations
import argparse
checksum=lambda b:sha256(b).hexdigest()
from check_start_hook import image
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_EIP,
    UC_X86_REG_ESP, UC_X86_REG_EFLAGS,
)

FRAME, PRIVATE, CALLER = 0x3fe100, 0x3fe400, 0x3fe600
GUARD, FRAME_SIZE = 16, 0x2c
LIMIT = 0xffffffff
ARITHMETIC_FLAGS = 0x8d5
REG = dict(eax=UC_X86_REG_EAX, ebx=UC_X86_REG_EBX, ecx=UC_X86_REG_ECX,
           edx=UC_X86_REG_EDX, esi=UC_X86_REG_ESI, edi=UC_X86_REG_EDI,
           ebp=UC_X86_REG_EBP, esp=UC_X86_REG_ESP, flags=UC_X86_REG_EFLAGS)
INITIAL = dict(eax=0xdeaf1387, ebx=0x4574e2a1, ecx=0x31685adb, edx=0xd81cb0c3,
               esi=0xafed10b1, edi=0x099743e1, ebp=0xa1befd25, flags=0x8d7)
FIELDS = (
    (0x04, 'rotation_x'), (0x08, 'current_player_sector'), (0x0c, 'wall_cursor'),
    (0x10, 'collision_clear'), (0x14, 'collision_retries'), (0x18, 'sector_num'),
    (0x1c, 'wall_stop'), (0x20, 'saved_hinge_angle'), (0x24, 'player'), (0x28, 'wall_start'),
)
READS = {
    'move_read_wall_start': ('eax', 0x28, 2),
    'move_read_wall_cursor_eax': ('eax', 0x0c, 4),
    'move_read_wall_cursor_edx': ('edx', 0x0c, 4),
    'move_read_sector_edx': ('edx', 0x18, 2),
    'move_read_sector_ebx': ('ebx', 0x18, 4),
    'move_read_player_eax': ('eax', 0x24, 2),
    'move_read_player_esi': ('esi', 0x24, 4),
}
STORES = {
    'move_store_wall_start': ('ebx', 0x28),
    'move_store_wall_stop': ('ebx', 0x1c),
    'move_store_wall_cursor': ('eax', 0x0c),
    'move_store_player': ('eax', 0x24),
}
PROBES = (
    dict(ebx=0x7fffffff, esi=1, flags=0x27, low=0x8000),
    dict(ebx=0xffffffff, esi=1, flags=0x857, low=0xffff),
    dict(ebx=0x80000000, esi=0x80000000, flags=0x203, low=0),
    dict(ebx=0x0000000f, esi=1, flags=0x8d7, low=0x7fff),
    dict(ebx=0x2174ff0d, esi=0xcfed10b1, flags=0x247, low=0x018e),
)


def wrapping_add(left, right, flags):
    total = left + right
    result = total & LIMIT
    flags &= ~ARITHMETIC_FLAGS
    flags |= int(total > LIMIT)
    if (result & 255).bit_count() % 2 == 0:
        flags |= 0x4
    if (left ^ right ^ result) & 0x10:
        flags |= 0x10
    if result == 0:
        flags |= 0x40
    if result & 0x80000000:
        flags |= 0x80
    if ~(left ^ right) & (left ^ result) & 0x80000000:
        flags |= 0x800
    return result, flags


def run(memory, symbol, code, address, vector, private):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0,len(memory))
    machine.mem_write(0,memory)
    machine.mem_write(address,code)
    frame = bytearray(b'\xb9'* (2*GUARD+FRAME_SIZE))
    pack_into('<I',frame,GUARD,0x0f45e2aa)
    for offset,name in FIELDS:
        value = 0x11530000 + offset * 0x01070000
        if offset in (0x18,0x24,0x28):
            value |= vector['low']
        else:
            value |= offset*91 + (vector['low']&31)
        pack_into('<I',frame,GUARD+offset,value)
    machine.mem_write(FRAME-GUARD,bytes(frame))
    state = dict(INITIAL,esp=FRAME)
    state.update({name:vector[name] for name in ('ebx','esi','flags')})
    state['eax'] ^= vector['low'] << 1
    start,stop = address,address+len(code)
    if private:
        assert address==PRIVATE and code.endswith(b'\xc3')
        state['esp'] = FRAME+4
        start,stop = CALLER,CALLER+5
        machine.mem_write(CALLER,b'\xe8'+pack('<i',address-stop))
        pack_into('<I',frame,GUARD,stop)
    for name,value in state.items():
        machine.reg_write(REG[name],value)
    expected = state.copy()
    if symbol in READS:
        result,offset,width = READS[symbol]
        offset += GUARD
        expected[result] = int.from_bytes(frame[offset:offset+width],'little',signed=(width==2)) & LIMIT
    elif symbol in STORES:
        source,offset = STORES[symbol]
        pack_into('<I',frame,GUARD+offset,state[source])
    else:
        assert symbol=='move_add_wall_count'
        expected['ebx'],expected['flags'] = wrapping_add(state['ebx'],state['esi'],state['flags'])
    machine.emu_start(start,stop,count=12)
    assert machine.reg_read(UC_X86_REG_EIP)==stop
    observed = {name:machine.reg_read(reg) for name,reg in REG.items()}
    assert observed==expected,(symbol,state,observed,expected)
    guard = bytes(machine.mem_read(FRAME-GUARD,len(frame)))
    assert guard==frame,(symbol,guard.hex(),frame.hex())
    return dict(initial=state,final=observed,guarded_frame=guard.hex(),
                guarded_frame_sha256=checksum(guard))



def main(exe,obj_path):
    ref=exe.read_bytes();assert checksum(ref)==TARGET_SHA256
    pointers=read_le_fixups(ref)['pointers'];memory=image(ref)
    obj=obj_path.read_bytes();raw,fields=verify_context(obj)
    assert not fields
    total=0
    for alias,begin,end,address in SECTIONS:
        symbol=next(name[:-1] for _,offset,name in reversed(MODEL['publics']) if offset<=begin)
        selected,refs=bind_section(obj,alias,address,{})
        assert not refs and selected==ref[address+0x25600:address+0x25600+len(selected)]
        verify_leaf_relocations(selected,refs,pointers,address,code_bindings={})
        code=raw[begin:end+1];assert code==selected+b'\xc3'
        for vector in PROBES:
            pinned=run(memory,symbol,selected,address,vector,False)
            placed=run(memory,symbol,selected,address,vector,False)
            private=run(memory,symbol,code,PRIVATE,vector,True)
            assert pinned==placed
            total+=1
    assert total==125
    print('PASS:105 C field bytes;125 original/placed/private arithmetic,register,flag and frame-guard oracle triples')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('obj',type=Path)
    args=parser.parse_args();main(args.exe,args.obj)
