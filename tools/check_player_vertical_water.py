"""Guarded synthetic scalar ABI replay of the 15 wide-store public calls."""
from struct import pack_into,pack
from pathlib import Path
from hashlib import sha256
import argparse
from le_fixups import read_le_fixups
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
import bind_player_vertical_water_fields as binder

from unicorn import (Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ,
                     UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE)
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
                               UC_X86_REG_EFLAGS)
CODE, RETURN, SP = 0x10000, 0x10100, 0x20080
HIT, TIMER, SECTOR = 0x6f89c, 0x1ba64, 0x5acfc
Z, Y, X = 0x5ad1c, 0x5ad5c, 0x5ad9c
MASK = 0xffffffff
REGISTERS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
             UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
             UC_X86_REG_EFLAGS)
EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP, FLAGS = range(len(REGISTERS))
POISON = (0x88d70000, 0x11110001, 0xfffe0002, 0x207e7fff, 0xacf48000, 0x5628ffff)
INPUT_FLAGS = 0x202, 0x246, 0x8d7


def add_flags(left, right, flags):
    result = (left + right) & MASK
    return ((flags & ~0x8d5) | int(left + right > MASK) |
            (4 if (result & 255).bit_count() % 2 == 0 else 0) |
            ((left ^ right ^ result) & 0x10) |
            (0x40 if result == 0 else 0) |
            (0x80 if result >> 31 else 0) |
            (0x800 if ~(left ^ right) & (left ^ result) & 0x80000000 else 0))


def sign_word(value):
    return (value | 0xffff0000) if value & 0x8000 else value


def replay(code, name, entry, slot, carrier, flags,fragment=None):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    for page in (CODE, SP & ~0xfff, HIT & ~0xfff, TIMER & ~0xfff, SECTOR & ~0xfff):
        cpu.mem_map(page, 0x1000)
    cpu.mem_write(CODE, code)
    word_offset, long_offset = slot * 2, slot * 4
    timer_word = carrier & 0xffff
    hit_word = timer_word
    sector_word = timer_word
    sector_pointer = SECTOR + word_offset
    region_starts = (HIT-12, TIMER-12, SECTOR-12, SP-16)
    before = [bytearray((i*37 + 17) & 255 for i in range(n)) for n in (64, 64, 256, 80)]
    pack_into('<H', before[0], 12 + word_offset, hit_word)
    pack_into('<H', before[1], 12 + word_offset, timer_word if name != 'store_timer' else timer_word ^ 0xffff)
    pack_into('<H', before[2], 12 + word_offset, sector_word)
    cleanup=32 if name=='save_sector' else 36 if name=='reload_sector' else 0
    return_slot=RETURN-4 if cleanup else RETURN
    if fragment is not None:return_slot=128 if name=='save_sector' else 0xffff4000 if name=='reload_sector' else RETURN
    pack_into('<I', before[3], 16, return_slot)
    if name == 'reload_sector':
        pack_into('<I', before[3], 16 + 0x24, sector_pointer)
        assert before[3][16 + 0x20:16 + 0x24] != before[3][16 + 0x24:16 + 0x28]
    initial = [carrier, carrier ^ 0x42508e3a, 0x81240321, carrier,
               0x143586c2, 0x389e1b9a, word_offset, SP, flags]
    if name in ('store_timer','read_timer'):initial[EAX]=carrier^0xa57c2468
    if name == 'word_offset':
        initial[EBX] = slot
        initial[EBP] = 0x8617ee52
    if name in ('z_pointer', 'y_pointer', 'x_pointer'):
        initial[EAX] = long_offset
    if name == 'z_pointer':
        initial[EBX] = Z
    if name == 'y_pointer':
        initial[EDX] = Y
    if name == 'sector_pointer':
        initial[EDX] = SECTOR
    if name == 'save_sector':
        initial[EDX] = sector_pointer
    for at, memory in zip(region_starts, before):
        cpu.mem_write(at, bytes(memory))
    for reg, value in zip(REGISTERS, initial):
        cpu.reg_write(reg, value)
    expected = [cpu.reg_read(reg) for reg in REGISTERS]
    expected[ESP] += (4+cleanup) if fragment is None else 0
    expected_memory = []
    if name == 'word_offset':
        expected[EBP] = word_offset
    elif name == 'read_hit_timer':
        expected[EAX] = sign_word(hit_word)
        expected_memory.append((UC_MEM_READ, HIT + word_offset, 2))
    elif name == 'read_sector':
        expected[EDX] = sign_word(sector_word)
        expected_memory.append((UC_MEM_READ, SECTOR + word_offset, 2))
    elif name == 'sector_base':
        expected[EDX] = SECTOR
    elif name == 'z_base':
        expected[EBX] = Z
    elif name == 'y_base':
        expected[EDX] = Y
    elif name in ('sector_pointer', 'z_pointer', 'y_pointer', 'x_pointer'):
        increments = {'sector_pointer': (EDX, SECTOR, word_offset),
                      'z_pointer': (EBX, Z, long_offset),
                      'y_pointer': (EDX, Y, long_offset),
                      'x_pointer': (EAX, long_offset, X)}
        destination, left, right = increments[name]
        expected[destination] = left + right
        expected[FLAGS] = add_flags(left, right, expected[FLAGS])
    elif name == 'save_sector':
        pack_into('<I', before[3], 16 + 0x20, sector_pointer)
        expected_memory.append((UC_MEM_WRITE, SP + 0x20, 4))
    elif name == 'reload_sector':
        expected[ECX] = sector_pointer
        expected_memory.append((UC_MEM_READ, SP + 0x24, 4))
    elif name == 'read_timer':
        expected[EAX] = (initial[EAX] & 0xffff0000) | timer_word
        expected_memory.append((UC_MEM_READ, TIMER + word_offset, 2))
    elif name == 'store_timer':
        pack_into('<H', before[1], 12 + word_offset, timer_word)
        expected_memory.append((UC_MEM_WRITE, TIMER + word_offset, 2))
    elif name == 'timer_carry':
        expected[ECX] = initial[EBX]
    else:
        raise AssertionError(name)
    if fragment is None:
        expected_memory.insert(0,(UC_MEM_WRITE,SP,4))
        expected_memory.append((UC_MEM_READ,SP,4))
    operations = []
    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE,
                 lambda uc, access, address, size, value, data:
                 operations.append((access, address, size)))
    start=CODE+entry;stop=CODE+entry+len(fragment) if fragment is not None else RETURN
    if fragment is not None:cpu.mem_write(CODE+entry,bytes(fragment))
    else:
        caller=RETURN-(9 if cleanup else 5)
        tail=b'\x8d\x64\x24'+bytes([cleanup]) if cleanup else b''
        cpu.mem_write(caller,b'\xe8'+pack('<i',CODE+entry-(caller+5))+tail)
        cpu.reg_write(UC_X86_REG_ESP,SP+4);start=caller
    cpu.emu_start(start,stop,count=16)
    assert cpu.reg_read(UC_X86_REG_EIP)==stop
    assert [cpu.reg_read(reg) for reg in REGISTERS] == expected, (name, slot, carrier, flags)
    assert operations == expected_memory, (name, operations, expected_memory)
    assert all(bytes(cpu.mem_read(at, len(memory))) == memory
               for at, memory in zip(region_starts, before))



def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    owner=ref[0x509ed:0x51a3d];assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    obj=(build/'pvwater.obj').read_bytes();binder.verify_context(obj)
    pointers=read_le_fixups(ref)['pointers'];mixed=bytearray(owner);slices=[];total=data=0
    for name,a,b,address in binder.SECTIONS:
        code,fields=binder.bind_section(obj,name,address,{})
        at=address-0x2b3ed;before=owner[at:at+len(code)];assert before==code
        verify_leaf_relocations(code,fields,pointers,address,code_bindings={})
        mixed[at:at+len(code)]=code;total+=len(code);data+=len(fields)
        slices.append((name.removeprefix('vertical_water_'),a,before,code))
    assert (len(slices),total,data)==(15,67,8) and mixed==owner
    code=bytearray(82)
    for n,(_,at,public) in enumerate(binder.MODEL['publics']):
        body,_=bind_leaf_details(obj,public,binder.DATA,address=CODE+at,functions={})
        end=binder.MODEL['publics'][n+1][1] if n+1<len(binder.PUBLICS) else 82
        assert len(body)==end-at and body[-1:]==b'\xc3';code[at:end]=body
    count=0
    for name,entry,before,placed in slices:
      for slot in (0,15):
       for carrier in POISON:
        for flags in INPUT_FLAGS:
            replay(bytes(code),name,entry,slot,carrier,flags)
            replay(bytes(code),name,entry,slot,carrier,flags,before)
            replay(bytes(code),name,entry,slot,carrier,flags,placed);count+=1
    controls=(
      ('save_sector',lambda b:b.__setitem__(-1,0x1c)),
      ('reload_sector',lambda b:b.__setitem__(-1,0x20)),
      ('read_timer',lambda b:b.__setitem__(0,0x90)),
      ('store_timer',lambda b:b.__setitem__(0,0x90)),
      ('timer_carry',lambda b:b.__setitem__(1,0xc1)),
    )
    for name,mutate in controls:
        _,entry,before,_=next(r for r in slices if r[0]==name)
        bad=bytearray(before);mutate(bad)
        try:replay(bytes(code),name,entry,15,0xacf48000,0x8d7,bad)
        except AssertionError:pass
        else:raise AssertionError('Water scalar oracle accepted mutation')
    assert count==540
    print('PASS:67 C bytes,8 DATA,15 placements;540 actual shadow CALLs and original/placed scalar pairs;5 mutations;32/36B real suffix cleanup, exact memory-access sizes, AX preservation and low-DX timer store;sector wire-width extrema not dereferenced')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('build',type=Path)
    a=p.parse_args();main(a.exe,a.build)
