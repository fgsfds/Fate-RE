"""Guarded synthetic pose-public CALLs and placed CMP flag checks."""
from struct import pack_into,pack
from pathlib import Path
from hashlib import sha256
import argparse
from le_fixups import read_le_fixups
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
import bind_player_pose_fields as binder

from unicorn import (Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ,
                     UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE)
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
                               UC_X86_REG_EFLAGS)
BASE, RETURN, SP = 0x10000, 0x10100, 0x20080
VIEW, STATUS, Z, Y, X = 0x5ae1c, 0x6319c, 0x5ad1c, 0x5ad5c, 0x5ad9c
MASK = 0xffffffff
REGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
        UC_X86_REG_EFLAGS)
EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP, FLAGS = range(len(REGS))
CARRIERS = (0, 0x30, 0x31, 0x007f8000, 0x7fffffff, 0x80000000, 0xffffffff)
INPUT_FLAGS = 0x202, 0x246, 0x8d7
FIELD_READS = dict(view_load=(VIEW, EBP), load_z=(Z, ECX), load_y=(Y, EBX), load_x=(X, EDX))
PLAYER_READS = dict(player_eax=EAX, player_edx=EDX, player_edi=EDI)
FRAME_READS = dict(shrink_input=(0x18, EDX), expand_input=(0x18, EAX), reload_player=(0xc, EAX))
COPIES = dict(shrink_sixteenth_input=EDX, shrink_value=EBX)


def signed(value, bits=32):
    return value if value < 1 << (bits-1) else value - (1 << bits)


def parity_zero_sign(result):
    return ((4 if (result & 255).bit_count() % 2 == 0 else 0) |
            (0x40 if result == 0 else 0) |
            (0x80 if result >> 31 else 0))


def cmp_flags(left, right, flags):
    result = (left-right) & MASK
    return ((flags & ~0x8d5) | parity_zero_sign(result) | int(left < right) |
            ((left ^ right ^ result) & 0x10) |
            (0x800 if (left ^ right) & (left ^ result) & 0x80000000 else 0))


def add_flags(left, right, flags):
    result = (left+right) & MASK
    return ((flags & ~0x8d5) | parity_zero_sign(result) | int(left+right > MASK) |
            ((left ^ right ^ result) & 0x10) |
            (0x800 if ~(left ^ right) & (left ^ result) & 0x80000000 else 0))


def replay(code, name, entry, stop_at, slot, carrier, flags,fragment=None):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    for page in sorted({BASE, SP & ~0xfff, VIEW & ~0xfff, STATUS & ~0xfff}):
        cpu.mem_map(page, 0x1000)
    cpu.mem_write(BASE, code)
    offset = slot * 4
    coordinates = bytearray((i*29+13) & 255 for i in range(352))
    status = bytearray((i*39+7) & 255 for i in range(88))
    frame = bytearray((i*59+3) & 255 for i in range(64))
    for index, address in enumerate((Z, Y, X, VIEW)):
        value = carrier if address == VIEW else (carrier ^ (0x8192a3b4 + index*719))
        pack_into('<I', coordinates, address-Z+12+offset, value)
    pack_into('<I', status, 12+offset, carrier)
    saved_player = 15-slot if name == 'save_player' else slot
    cleanup=24 if name in (*FRAME_READS,'save_player') else 0
    pack_into('<I', frame, 16,RETURN-4 if cleanup else RETURN)
    pack_into('<i', frame, 16+0xc, saved_player)
    pack_into('<I', frame, 16+0x18, carrier)
    regions = ((Z-12, coordinates), (STATUS-12, status), (SP-16, frame))
    for address, memory in regions:
        cpu.mem_write(address, bytes(memory))
    gprs = [carrier, carrier ^ 0xba3620c9, 0x7403ad1c, carrier,
            (carrier & 0xffff0000) | slot, 0x71a300b4, offset, SP, flags]
    if name == 'view_load':
        gprs[EAX] = offset
    if name in ('can_shrink', *COPIES):
        gprs[EBP] = carrier
    if name in ('player_copy', 'save_player'):
        gprs[EAX] = slot
    if name == 'dword_offset':
        gprs[EBP] = slot
    if name == 'sound_y':
        gprs[EAX] = Y
    if name == 'sound_x':
        gprs[ECX] = X
    for reg, value in zip(REGS, gprs):
        cpu.reg_write(reg, value)
    expected = [cpu.reg_read(reg) for reg in REGS]
    memory_trace = []
    undefined = 0
    if name in PLAYER_READS:
        expected[PLAYER_READS[name]] = slot
    elif name in FRAME_READS:
        disp, dest = FRAME_READS[name]
        expected[dest] = saved_player if disp == 0xc else carrier
        memory_trace.append((UC_MEM_READ, SP+disp, 4))
    elif name in ('shrink_bit', 'expand_bit'):
        dest = EDX if name == 'shrink_bit' else EAX
        expected[dest] = signed(carrier & 0xffff, 16) & MASK
    elif name in FIELD_READS:
        addr, dest = FIELD_READS[name]
        start = addr-Z+12+offset
        expected[dest] = int.from_bytes(coordinates[start:start+4], 'little')
        memory_trace.append((UC_MEM_READ, addr+offset, 4))
    elif name in ('can_shrink', 'inactive'):
        other = 0x30 if name == 'can_shrink' else 0
        if name == 'inactive':
            memory_trace.append((UC_MEM_READ, STATUS+offset, 4))
        if stop_at is None:
            value = int(signed(carrier) > other if name == 'can_shrink' else signed(carrier) < 0)
            expected[EAX] = value
            expected[FLAGS] = (flags & ~0x8d5) | parity_zero_sign(value)
            undefined = 0x10
        else:
            expected[FLAGS] = cmp_flags(carrier, other, flags)
    elif name in COPIES:
        expected[COPIES[name]] = carrier
    elif name == 'player_copy':
        expected[EBP] = slot
    elif name == 'save_player':
        memory_trace.append((UC_MEM_WRITE, SP+0xc, 4))
        pack_into('<i', frame, 16+0xc, slot)
    elif name == 'dword_offset':
        expected[EBP] = offset
        expected[FLAGS] = (flags & ~0x8d5) | parity_zero_sign(offset)
        undefined = 0x810  # AF and OF are undefined for this shift count.
    elif name in ('sound_y', 'sound_x'):
        dest = EAX if name == 'sound_y' else ECX
        expected[dest] += offset
        expected[FLAGS] = add_flags(gprs[dest], offset, flags)
    else:
        raise AssertionError(name)
    if stop_at is None:
        expected[ESP] += 4+cleanup
        memory_trace.insert(0,(UC_MEM_WRITE,SP,4))
        memory_trace.append((UC_MEM_READ, SP, 4))
        end = RETURN
    else:
        end = BASE+stop_at
    seen = []
    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE,
                 lambda uc, access, addr, size, val, data: seen.append((access, addr, size)))
    start=BASE+entry
    if fragment is not None:cpu.mem_write(start,bytes(fragment))
    if stop_at is None:
        caller=RETURN-(9 if cleanup else 5)
        tail=b'\x8d\x64\x24'+bytes([cleanup]) if cleanup else b''
        cpu.mem_write(caller,b'\xe8'+pack('<i',BASE+entry-(caller+5))+tail)
        cpu.reg_write(UC_X86_REG_ESP,SP+4);start=caller
    cpu.emu_start(start,end,count=16)
    assert cpu.reg_read(UC_X86_REG_EIP) == end, name
    observed = [cpu.reg_read(reg) for reg in REGS]
    assert observed[:8] == expected[:8], (name, slot, carrier, expected, observed)
    assert (observed[FLAGS] & ~undefined) == (expected[FLAGS] & ~undefined), (name, slot, carrier, flags)
    assert seen == memory_trace, (name, seen, memory_trace)
    assert all(bytes(cpu.mem_read(addr, len(memory))) == memory for addr, memory in regions), name



def main(exe,build):
    ref=exe.read_bytes();assert sha256(ref).hexdigest()==TARGET_SHA256
    owner=ref[0x509ed:0x51a3d];assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    obj=(build/'pposfld.obj').read_bytes();binder.verify_context(obj)
    pointers=read_le_fixups(ref)['pointers'];slices=[];total=data=0
    for symbol,a,b,address in binder.SECTIONS:
        body,fields=binder.bind_section(obj,symbol,address,{})
        original=owner[address-0x2b3ed:address-0x2b3ed+len(body)];assert body==original
        verify_leaf_relocations(body,fields,pointers,address,code_bindings={});total+=len(body);data+=len(fields)
        n=max(n for n,r in enumerate(binder.MODEL['publics']) if r[1]<=a)
        name=binder.PUBLICS[n].removeprefix('pose_fields_').removesuffix('_')
        slices.append((name,a,b,original,body))
    assert (len(slices),total,data)==(23,82,5)
    code=bytearray(109)
    for n,(_,at,public) in enumerate(binder.MODEL['publics']):
        body,_=bind_leaf_details(obj,public,binder.DATA,address=BASE+at,functions={})
        end=binder.MODEL['publics'][n+1][1] if n+1<len(binder.PUBLICS) else 109
        assert len(body)==end-at;code[at:end]=body
    count=pairs=0
    for name,entry in ((n.removeprefix('pose_fields_').removesuffix('_'),at) for _,at,n in binder.MODEL['publics']):
      for slot in (0,15):
       for carrier in CARRIERS:
        for flags in INPUT_FLAGS:
            replay(bytes(code),name,entry,None,slot,carrier,flags);count+=1
    for name,a,b,before,after in slices:
      for slot in (0,15):
       for carrier in CARRIERS:
        for flags in INPUT_FLAGS:
            replay(bytes(code),name,a,b,slot,carrier,flags,before)
            replay(bytes(code),name,a,b,slot,carrier,flags,after);pairs+=1
    # Explicit selected comparison flags are distinct from normalized returns.
    for name,a,b in (('can_shrink',0x23,0x26),('inactive',0x56,0x5d)):
      for slot in (0,15):
       for carrier in CARRIERS:
        for flags in INPUT_FLAGS:
            replay(bytes(code),name,a,b,slot,carrier,flags);count+=1
    controls=(('shrink_input',0xc,0xf,0x14,0xffffffff),
              ('save_player',0x38,0x3b,8,0),
              ('reload_player',0x68,0x6b,0x10,0),
              ('can_shrink',0x23,0x25,0x31,0x31),
              ('inactive',0x56,0x5e,0x9d,0),
              ('load_z',0x41,0x42,0x88,0))
    for name,a,at,value,carrier in controls:
        bad=bytearray(code);bad[at]=value
        try:replay(bytes(bad),name,a,None,15,carrier,0x8d7)
        except AssertionError:pass
        else:raise AssertionError('Pose scalar oracle accepted mutation')
    assert (count,pairs)==(966,966)
    print('PASS:82 C bytes,5 DATA,23 cuts;966 private CALL/CMP checks;966 original/placed scalar pairs;6 mutations;real24B suffix cleanup, saved-player/input homes, callback-current coordinate loads and Boolean/producer flags separated')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('build',type=Path)
    a=p.parse_args();main(a.exe,a.build)
