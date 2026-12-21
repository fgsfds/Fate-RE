"""Compare private frame controls with the complete pushmove implementation."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EBP, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP,
    UC_X86_REG_EFLAGS, UC_X86_REG_EIP,
)
from verify_c_leaf import (
    LEAF_CODE_SLICES, DATA_OFFSETS, FUNCTION_ADDRESSES,
    bind_leaf_details, verify_leaf_relocations,
)
from le_fixups import read_le_fixups
from compare_exe import TARGET_SHA256
ENTRY = 0x53edd
PRIVATE, CALLER = 0x10000, 0x10100
BASE, FRAME = 0x20000, 0x20200
GUARD, FRAME_SIZE = 16, 0x40
SECTOR, Z, OLD_NEIGHBOR, NEW_NEIGHBOR = 0x20600, 0x20604, 0x20620, 0x20640
DX, DY = 0x13572468, 0xfedcba98
FLAGS = 0x8d7
REGISTERS = {
    'eax': UC_X86_REG_EAX, 'ebx': UC_X86_REG_EBX, 'ecx': UC_X86_REG_ECX,
    'edx': UC_X86_REG_EDX, 'ebp': UC_X86_REG_EBP, 'esi': UC_X86_REG_ESI,
    'edi': UC_X86_REG_EDI, 'esp': UC_X86_REG_ESP, 'eflags': UC_X86_REG_EFLAGS,
}
INITIAL = {
    'eax': 0x12345678, 'ebx': 0x23456789, 'ecx': 0x3456789a,
    'edx': NEW_NEIGHBOR, 'ebp': 0x456789ab, 'esi': 0x56789abc,
    'edi': 0x6789abcd, 'eflags': FLAGS,
}
READ_FIELDS = {
    'stack_read_dx_': ('ebx', 0x20, 4),
    'stack_read_dy_': ('edx', 0x24, 4),
    'stack_read_pass_': ('ecx', 0x04, 4),
    'stack_read_queue_index_': ('eax', 0x34, 2),
    'stack_read_dy_bx_': ('ebx', 0x24, 4),
    'stack_read_dx_dx_': ('edx', 0x20, 4),
}
STORE_FIELDS = {
    'stack_store_neighbor_': ('edx', 0x14),
    'stack_store_pass_cx_': ('ecx', 0x04),
    'stack_store_pass_bx_': ('ebx', 0x04),
    'stack_store_queue_index_': ('ebx', 0x34),
    'stack_store_dx_': ('edx', 0x20),
    'stack_store_dy_': ('eax', 0x24),
}
PLACED_INPUTS = {0x3c: {'ecx': 0}, 0x32e: {'ebx': 0xffffffff}, 0x40: {'ebx': 0}}
INDEX_PROBES = (0x4abc80c7, 0xf2347ffe)


def checksum(value):
    return sha256(value).hexdigest()


def run(code, symbol, address, queue_index, normal=False):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(address & ~0xfff, 0x1000)
    uc.mem_map(BASE, 0x1000)
    guarded = bytearray(b'\xcd' * (FRAME_SIZE + 2 * GUARD))
    pack_into('<I', guarded, GUARD, 0x11ab22cd)
    # Actual by-value argument copy in the private call, or actual owner
    # fields in the placed run. The union shares a full dword and low short.
    values = (-1, SECTOR, Z, 1, OLD_NEIGHBOR, 31, 0x15555555,
              DX, DY, 3, -2, 96, queue_index)
    frame_tail = pack('<13I', *(value & 0xffffffff for value in values))
    guarded[GUARD + 4:GUARD + 4 + len(frame_tail)] = frame_tail
    uc.mem_write(FRAME - GUARD, bytes(guarded))
    uc.mem_write(address, code)
    esp = FRAME
    start, stop = address, address + len(code)
    if normal:
        assert address == PRIVATE and code[-1] == 0xc3
        esp += 4
        start, stop = CALLER, CALLER + 5
        uc.mem_write(CALLER, b'\xe8' + pack('<i', address - stop))
        pack_into('<I', guarded, GUARD, stop)
    else:
        assert code[-1] != 0xc3
    expected = dict(INITIAL, esp=esp)
    if not normal:
        expected.update(PLACED_INPUTS.get(address - ENTRY, {}))
    for name, value in expected.items():
        uc.reg_write(REGISTERS[name], value)
    if symbol in READ_FIELDS:
        name, offset, width = READ_FIELDS[symbol]
        field = guarded[GUARD + offset:GUARD + offset + width]
        expected[name] = int.from_bytes(field, 'little', signed=(width == 2)) & 0xffffffff
    else:
        name, offset = STORE_FIELDS[symbol]
        pack_into('<I', guarded, GUARD + offset, expected[name])

    uc.emu_start(start, stop, count=12)
    assert uc.reg_read(UC_X86_REG_EIP) == stop
    actual = {name: uc.reg_read(register) for name, register in REGISTERS.items()}
    assert actual == expected, (symbol, normal, expected, actual)
    assert uc.mem_read(FRAME - GUARD, len(guarded)) == guarded, (symbol, normal)
    return dict(entry=address, start=start, stop=stop, registers=actual,
                queue_index_word=queue_index, guarded_frame_sha256=checksum(guarded))


def frame_controls():
    """The suffix gives the offset within the full function, in hex."""
    for name, (public, start, end, _) in LEAF_CODE_SLICES.items():
        if name.startswith('pushmove_frame_'):
            offset = int(name.split('_')[2], 16)
            yield name, public, ENTRY + 0x25600 + offset, end - start


def check(executable, obj):
    assert checksum(executable)==TARGET_SHA256
    pointers=read_le_fixups(executable)['pointers']
    normal=placed=total=0
    for public in sorted(READ_FIELDS.keys() | STORE_FIELDS.keys()):
        code,refs=bind_leaf_details(obj,public,DATA_OFFSETS,functions=FUNCTION_ADDRESSES)
        assert not refs and code[-1:]==b'\xc3'
        probes=INDEX_PROBES if public=='stack_read_queue_index_' else INDEX_PROBES[:1]
        for index in probes:
            run(code,public,PRIVATE,index,normal=True);normal+=1
    for symbol,public,offset,size in frame_controls():
        address=offset-0x25600;codes={}
        body,refs=bind_leaf_details(obj,symbol,DATA_OFFSETS,address=address,
                                   functions=FUNCTION_ADDRESSES,code_bindings=codes)
        assert not refs and not codes and len(body)==size
        assert body==executable[offset:offset+size]
        verify_leaf_relocations(body,refs,pointers,address,code_bindings=codes)
        probes=INDEX_PROBES if public=='stack_read_queue_index_' else INDEX_PROBES[:1]
        for index in probes:
            run(body,public,address,index);placed+=1
        total+=size
    assert (normal,placed,total)==(13,24,87),(normal,placed,total)
    print(f'PASS: {normal} private CALL/RET and {placed} placed register/frame/flag checks; {total} bytes, zero relocations')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('object',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.object.read_bytes())
