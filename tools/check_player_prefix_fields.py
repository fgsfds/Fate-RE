"""Guard the actual deferred-clip private scalar and caller-owned stack ABI."""
from struct import pack_into

from unicorn import (Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ,
                     UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE)
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                               UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP,
                               UC_X86_REG_EFLAGS)

CODE, RET, SP = 0x10000, 0x10100, 0x20080
HIT_Y, HIT_X, HIT_OUT, ACTIVE = 0x7093c, 0x7097c, 0x6f87c, 0x630ac
SECTOR, Z, Y, X = 0x5acfc, 0x5ad1c, 0x5ad5c, 0x5ad9c
MASK = 0xffffffff
REGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
        UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
        UC_X86_REG_EFLAGS)
EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP, FLAGS = range(len(REGS))
VALUES = (0x8da00000, 0x5f700007, 0x9be4005b, 0x11cc7fff, 0x80de8000, 0xe9a0ffff)
INPUT_FLAGS = (0x202, 0x246, 0x8d7)


def parity_zero_sign(result):
    return ((4 if (result & 255).bit_count() % 2 == 0 else 0) |
            (0x40 if result == 0 else 0) | (0x80 if result >> 31 else 0))


def add_flags(left,right,flags):
    result = (left+right) & MASK
    return ((flags & ~0x8d5) | parity_zero_sign(result) | int(left+right > MASK) |
            ((left ^ right ^ result) & 0x10) |
            (0x800 if ~(left ^ right) & (left ^ result) & 0x80000000 else 0))


def replay(code, op, entry, slot, carrier, flags, base):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    starts = (HIT_Y-12, HIT_OUT-12, ACTIVE-12, SP-16)
    for page in sorted({CODE, *(addr & ~0xfff for addr in starts)}):
        cpu.mem_map(page, 0x1000)
    cpu.mem_write(CODE, code)
    hits, out, activity, stack = (
        bytearray((i*29 + n*71 + 19) & 255 for i in range(size))
        for n,size in enumerate((160,56,40,88)))
    guards = (hits,out,activity,stack)
    offset = slot * 4
    pack_into('<I',hits,HIT_Y-starts[0]+offset,carrier)
    pack_into('<I',hits,HIT_X-starts[0]+offset,carrier ^ 0xc91af212)
    pack_into('<IIIIII',stack,16,RET-4 if op in ('save_z','reload_z') else RET,carrier,128,1024,1024,0)
    z_pointer = Z + offset
    pack_into('<I',stack,16+0x28,z_pointer if op=='reload_z' else Z+(15-slot)*4)
    for address, memory in zip(starts,guards):
        cpu.mem_write(address,bytes(memory))
    registers = [carrier, 0x751ab1cf, SECTOR, carrier ^ 0xccf7b9e2, 0xc3ab0000|slot,
                 slot, 2*slot, SP, flags]
    if op == 'coordinate_offset':
        registers[EAX] = slot
    if op in ('read_y','read_x','coordinate','x_pointer'):
        registers[EAX] = offset
    if op == 'coordinate':
        registers[EDX] = base
    if op == 'save_z':
        registers[EDX] = z_pointer
    for register,value in zip(REGS,registers):
        cpu.reg_write(register,value)
    expected = [cpu.reg_read(register) for register in REGS]
    framed=op in ('save_z','reload_z')
    expected[ESP] += 44 if framed else 4
    access = []
    undefined = 0
    if op == 'player':
        expected[EAX] = slot
    elif op == 'coordinate_offset':
        expected[EAX] = offset
        expected[FLAGS] = (flags & ~0x8d5) | parity_zero_sign(offset)
        undefined = 0x810  # Multi-bit SHL leaves OF and AF undefined.
    elif op == 'read_y':
        expected[EDX] = carrier
        access.append((UC_MEM_READ,HIT_Y+offset,4))
    elif op == 'read_x':
        expected[EBX] = carrier ^ 0xc91af212
        access.append((UC_MEM_READ,HIT_X+offset,4))
    elif op == 'sector_pointer':
        expected[ECX] = SECTOR + 2*slot
        expected[FLAGS] = add_flags(SECTOR,2*slot,flags)
    elif op == 'z_base':
        expected[EDX] = Z
    elif op == 'coordinate':
        expected[EDX] = base + offset
        expected[FLAGS] = add_flags(base,offset,flags)
    elif op == 'x_pointer':
        expected[EAX] = X + offset
        expected[FLAGS] = add_flags(offset,X,flags)
    elif op == 'save_z':
        pack_into('<I',stack,16+0x28,z_pointer)
        access.append((UC_MEM_WRITE,SP+0x28,4))
    elif op == 'reload_z':
        expected[EBX] = z_pointer
        access.append((UC_MEM_READ,SP+0x28,4))
    elif op == 'save_hit':
        pack_into('<H',out,12+2*slot,carrier & 0xffff)
        access.append((UC_MEM_WRITE,HIT_OUT+2*slot,2))
    elif op == 'set_active':
        activity[12+slot] = 1
        access.append((UC_MEM_WRITE,ACTIVE+slot,1))
    else:
        raise AssertionError(op)
    access.insert(0,(UC_MEM_WRITE,SP,4))
    access.append((UC_MEM_READ,SP,4))
    seen = []
    cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE,
                 lambda uc, kind, addr, size, value, data: seen.append((kind,addr,size)))
    from struct import pack
    caller=RET-9 if framed else RET-5
    cpu.mem_write(caller,b'\xe8'+pack('<i',CODE+entry-(caller+5))+(b'\x8d\x64\x24\x28' if framed else b''))
    cpu.reg_write(UC_X86_REG_ESP,SP+4)
    cpu.emu_start(caller, RET, count=8)
    assert cpu.reg_read(UC_X86_REG_EIP) == RET
    observed = [cpu.reg_read(register) for register in REGS]
    assert observed[:8] == expected[:8], (op,slot,carrier)
    assert (observed[FLAGS] & ~undefined) == (expected[FLAGS] & ~undefined), (op,slot,carrier)
    assert seen == access, (op,seen,access)
    assert all(bytes(cpu.mem_read(addr,len(memory))) == memory for addr,memory in zip(starts,guards))


from pathlib import Path
from hashlib import sha256
import argparse
from verify_c_leaf import TARGET_SHA256,bind_leaf_details,verify_leaf_relocations
from le_fixups import read_le_fixups

def checked_program(exe,build,binder,unit):
    reference=exe.read_bytes()
    assert sha256(reference).hexdigest()==TARGET_SHA256
    owner=reference[0x509ed:0x509ed+4176]
    assert sha256(owner).hexdigest()=='32df287ca9e92ec51227e4cb259c6caa2310a96db97bd74e73d4de2c74e7429d'
    pointers=read_le_fixups(reference)['pointers']
    blob=(build/(unit+'.obj')).read_bytes()
    raw,_=binder.verify_context(blob)
    private=bytearray(raw)
    starts=[row[1] for row in binder.MODEL['publics']]+[len(raw)]
    for (_,at,name),end in zip(binder.MODEL['publics'],starts[1:]):
        code,_=bind_leaf_details(blob,name,binder.DATA,address=CODE+at,functions=binder.FUNCTIONS)
        assert len(code)==end-at
        private[at:end]=code
    for name,a,b,address in binder.SECTIONS:
        code,fields=binder.bind_section(blob,name,address,{})
        assert code==reference[address+0x25600:address+0x25600+len(code)]
        verify_leaf_relocations(code,fields,pointers,address,code_bindings={})
    return bytes(private)

import bind_player_prefix_fields as binder

def main(exe,build):
    code=checked_program(exe,build,binder,'pprefix')
    count=0
    for _,entry,name in binder.MODEL['publics']:
        op=name.removeprefix('deferred_clip_fields_').removesuffix('_')
        for base in (Z,Y) if op=='coordinate' else (Z,):
            for slot in (0,15):
                for carrier in VALUES:
                    for flags in INPUT_FLAGS:
                        replay(code,op,entry,slot,carrier,flags,base);count+=1
    assert count==468
    print('PASS:55 exact placed bytes,6 DATA;468 guarded actual CALLs,40-byte caller suffix cleanup;all registers,defined flags,memory widths and neighbors;no gameplay callbacks')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args=parser.parse_args();main(args.exe,args.build)
