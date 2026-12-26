"""Check the native argument copy against memcpy, segmented state and caller boundaries."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_GRP_JUMP, CS_GRP_CALL
from capstone.x86 import X86_OP_IMM
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EIP, UC_X86_REG_EFLAGS, UC_X86_REG_DS, UC_X86_REG_ES,
    UC_X86_REG_SS, UC_X86_REG_GDTR,
)
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)

SOURCE, DEST, STACK = 0x200010, 0x210010, 0x3ff000
BUFFER = 1024
PAYLOAD = bytes((i * 73 + 19) & 255 for i in range(BUFFER))
KEEP = (UC_X86_REG_EBX, UC_X86_REG_EDX, UC_X86_REG_EBP)
COUNTS = (0, 1, 2, 3, 4, 7, 16, 255, 256, 513)


def exercise(body, entry, count, source_alignment, dest_alignment):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    # DS/SS are flat; incoming ES has a distinct selector and a 1MiB base.
    cpu.mem_write(0x1000, pack('<QQQQ', 0, 0x00cf9a000000ffff,
                             0x00cf92000000ffff, 0x00cf92100000ffff))
    cpu.reg_write(UC_X86_REG_GDTR, (0, 0x1000, 31, 0))
    cpu.reg_write(UC_X86_REG_DS, 0x10)
    cpu.reg_write(UC_X86_REG_SS, 0x10)
    cpu.reg_write(UC_X86_REG_ES, 0x18)
    cpu.mem_write(entry, body)
    cpu.mem_write(SOURCE - 16, b'left' * 4 + PAYLOAD + b'edge' * 4)
    cpu.mem_write(DEST - 16, b'left' * 4 + b'\xa5' * BUFFER + b'edge' * 4)
    cpu.mem_write(STACK - 128, b'\x93' * 144)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.reg_write(UC_X86_REG_EAX, 0xdeadbeef)
    cpu.reg_write(UC_X86_REG_ECX, count)
    cpu.reg_write(UC_X86_REG_ESI, SOURCE + source_alignment)
    cpu.reg_write(UC_X86_REG_EDI, DEST + dest_alignment)
    cpu.reg_write(UC_X86_REG_EFLAGS, 0xac7)  # DF clear; dirty arithmetic flags.
    for index, reg in enumerate(KEEP):
        cpu.reg_write(reg, 0xaabb0000 + index)
    cpu.emu_start(entry, entry + len(body), count=2048)
    expected = bytearray(b'\xa5' * BUFFER)
    expected[dest_alignment:dest_alignment + count] = PAYLOAD[source_alignment:source_alignment + count]
    assert cpu.mem_read(DEST - 16, BUFFER + 32) == b'left' * 4 + expected + b'edge' * 4
    assert cpu.mem_read(SOURCE - 16, BUFFER + 32) == b'left' * 4 + PAYLOAD + b'edge' * 4
    assert cpu.reg_read(UC_X86_REG_EIP) == entry + len(body)
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    assert cpu.reg_read(UC_X86_REG_EAX) == count
    assert cpu.reg_read(UC_X86_REG_ECX) == 0
    assert cpu.reg_read(UC_X86_REG_ESI) == SOURCE + source_alignment + count
    assert cpu.reg_read(UC_X86_REG_EDI) == DEST + dest_alignment
    assert all(cpu.reg_read(reg) == 0xaabb0000 + index for index, reg in enumerate(KEEP))
    assert cpu.reg_read(UC_X86_REG_DS) == cpu.reg_read(UC_X86_REG_SS) == 0x10
    assert cpu.reg_read(UC_X86_REG_ES) == 0x18
    remainder = count & 3
    flags = (0x40 if remainder == 0 else 0) | (4 if remainder.bit_count() % 2 == 0 else 0)
    assert cpu.reg_read(UC_X86_REG_EFLAGS) & 0x8c5 == flags
    assert cpu.mem_read(STACK - 128, 120) == b'\x93' * 120
    assert cpu.mem_read(STACK, 16) == b'\x93' * 16


def mutate_external(blob, before, after):
    """Change an equal-length OMF external name without corrupting its checksum."""
    assert len(before)==len(after) and before!=after
    result,at,changed=bytearray(),0,False
    while at<len(blob):
        kind,length=blob[at],int.from_bytes(blob[at+1:at+3],'little')
        record=bytearray(blob[at:at+3+length])
        if kind==0x8c and before in record[3:-1]:
            record[3:-1]=record[3:-1].replace(before,after)
            record[-1]=(-sum(record[:-1]))&255
            changed=True
        result.extend(record)
        at+=3+length
    assert changed and at==len(blob)
    return bytes(result)


def mutate_code(blob, offset, replacement):
    result, changed, at = bytearray(), False, 0
    while at < len(blob):
        kind, length = blob[at], int.from_bytes(blob[at + 1:at + 3], 'little')
        record = bytearray(blob[at:at + 3 + length])
        if kind == 0xa1 and record[3] == 1:
            start = int.from_bytes(record[4:8], 'little')
            if start <= offset < start + length - 6:
                record[8 + offset - start] = replacement
                record[-1] = (-sum(record[:-1])) & 255
                changed = True
        result.extend(record)
        at += 3 + length
    assert changed and at == len(blob)
    return bytes(result)



def add_prefix_fixup(blob):
    # Valid FIXUPP32 record: DWORD at CODE+1, segment target 1, no displacement.
    payload = bytes.fromhex('e4 01 54 01')
    record = bytes((0x9d, len(payload) + 1, 0)) + payload
    record += bytes(((-sum(record)) & 255,))
    at = 0
    while at < len(blob):
        kind, length = blob[at], int.from_bytes(blob[at + 1:at + 3], 'little')
        end = at + 3 + length
        if kind == 0xa1 and blob[at + 3] == 1:
            return blob[:end] + record + blob[end:]
        at = end
    raise AssertionError('Missing CODE LEDATA32')


def check(executable, obj, initargv):
    pointers = read_le_fixups(executable)['pointers']
    dis = Cs(CS_ARCH_X86, CS_MODE_32)
    dis.detail = True
    cases = list(product(COUNTS, range(4), range(4)))
    raw, owner_size = LEAVES['__Init_Argv_']
    owner, size = raw - 0x25600, 22
    caller, _ = bind_leaf_details(initargv, '__Init_Argv_', DATA_OFFSETS, address=owner,
                                  functions=FUNCTION_ADDRESSES)
    assert caller == executable[raw:raw + owner_size]
    symbol = 'memcpy_'
    wrapper, refs = bind_leaf_details(obj, symbol, {}, address=LEAVES[symbol][0] - 0x25600)
    code = bytes(caller[78:100])
    entry = owner + 78
    original = executable[raw + 78:raw + 100]
    assert len(code) == size and code == original == wrapper[9:31] and not refs
    verify_leaf_relocations(code, refs, pointers, entry)
    instructions = list(dis.disasm(executable[owner + 0x25600:owner + 0x25600 + owner_size], owner))
    assert sum(ins.size for ins in instructions) == owner_size
    assert entry in {ins.address for ins in instructions}
    assert entry + size in {ins.address for ins in instructions}
    for ins in instructions:
        if (ins.group(CS_GRP_JUMP) or ins.group(CS_GRP_CALL)) and ins.operands[0].type == X86_OP_IMM:
            assert not entry < ins.operands[0].imm < entry + size
    for case in cases:
        exercise(original, entry, *case)
        exercise(code, entry, *case)
    for offset, replacement in ((0, 0x52), (32, 0xd8), (36, 0xcb)):
        try:
            bind_leaf_details(mutate_code(obj, offset, replacement), symbol, {}, address=entry)
        except ValueError as error:
            assert str(error) == 'Compiler private context bytes differ', str(error)
        else:
            raise AssertionError('Standalone compiler wrapper mutation accepted')
    try:
        bind_leaf_details(add_prefix_fixup(obj), symbol, {}, address=entry)
    except ValueError as error:
        assert str(error) == 'Compiler context fixup records differ', str(error)
    else:
        raise AssertionError('Standalone compiler relocation mutation accepted')
    print(f'PASS: 1 native argument copy, 22 exact bytes, no LE pointers, {len(cases)} segmented original/restored cases per owner, 4 private-context mutation rejections')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('initializer', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes(), args.initializer.read_bytes())
