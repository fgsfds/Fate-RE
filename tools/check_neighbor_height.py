"""Exercise nearest adjacent ceilings and floors in both height directions."""
import argparse
from pathlib import Path
from struct import pack, pack_into

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as x86

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations

SYMBOL = 'nextsectorneighborz_'
RAW, SIZE = LEAVES[SYMBOL]
ENTRY, STACK, STOP = RAW - 0x25600, 0x3ff000, 0x3fff00
SECTOR, WALL = DS + DATA_OFFSETS['_sector'], DS + DATA_OFFSETS['_wall']
ARGS = (x86.UC_X86_REG_EAX, x86.UC_X86_REG_EDX, x86.UC_X86_REG_EBX, x86.UC_X86_REG_ECX)
SAVED = (x86.UC_X86_REG_EBP, x86.UC_X86_REG_EDI, x86.UC_X86_REG_ESI)

# Each pair contains the ceiling and floor Z. The source sector is number 8.
HEIGHTS = ((-91, 34), (-52, 18), (-81, 62), (-52, 18), (-100, 10),
           (-2147483648, 2147483647))
LINKS = (-1, 4, 2, 0, 1, 3, -1)
# Links, reference Z, plane, direction, expected sector. Equal heights never win.
CASES = (
    (LINKS, 10, 1, 1, 1),
    (LINKS, 18, 1, 1, 0),
    (LINKS, 34, 1, -1, 1),
    (LINKS, 10, 1, -1, -1),
    (LINKS, -100, -1, 1, 0),
    (LINKS, -52, -1, -1, 2),
    (LINKS, -52, -1, 1, -1),
    ((-1,), -90, 0, 0, -1),
    ((3, 1), 20, 1, 0, 3),
    ((1, 3), -80, 0, 1, 1),
    ((5,), 0, 1, 1, -1),
    ((5,), 0, -1, -1, -1),
)


def exercise(memory, body, links, z, plane, direction, expected):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(ENTRY, body)
    sectors, walls = bytearray(40 * 9), bytearray(32 * (len(links) + 6))
    pack_into('<hh', sectors, 8 * 40, 5, len(links))
    for i, (ceiling, floor) in enumerate(HEIGHTS):
        pack_into('<ii', sectors, i * 40 + 4, ceiling, floor)
    for i, target in enumerate(links, 5):
        pack_into('<h', walls, 32 * i + 12, target)
    cpu.mem_write(SECTOR, bytes(sectors))
    cpu.mem_write(WALL, bytes(walls))
    cpu.mem_write(STACK, pack('<I', STOP) + b'\xad' * 16)
    cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
    for reg in SAVED:
        cpu.reg_write(reg, 0x12340000 + reg)
    # Short arguments use only the low half even when their high halves are dirty.
    values = (0x21560008, z, 0x31200000 | (plane & 65535), 0x57300000 | (direction & 65535))
    for reg, value in zip(ARGS, values):
        cpu.reg_write(reg, value & 0xffffffff)
    cpu.emu_start(ENTRY, STOP, count=2000)
    assert cpu.reg_read(x86.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK + 4
    assert cpu.mem_read(STACK + 4, 16) == b'\xad' * 16
    assert all(cpu.reg_read(reg) == 0x12340000 + reg for reg in SAVED)
    result = cpu.reg_read(x86.UC_X86_REG_EAX)
    assert result == expected & 0xffffffff, (links, z, plane, direction, expected, result)
    assert cpu.mem_read(SECTOR, len(sectors)) == sectors
    assert cpu.mem_read(WALL, len(walls)) == walls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    exe, obj = args.executable.read_bytes(), args.object.read_bytes()
    code, refs = bind_leaf_details(obj, SYMBOL, DATA_OFFSETS, address=ENTRY, functions=FUNCTION_ADDRESSES)
    assert len(code) == SIZE and code == exe[RAW:RAW + SIZE]
    verify_leaf_relocations(code, refs, read_le_fixups(exe)['pointers'], ENTRY)
    assert len(refs) == 5
    restored, _ = bind_leaf_details(obj, SYMBOL, {k: DS + v for k, v in DATA_OFFSETS.items()},
                                    address=ENTRY, functions=FUNCTION_ADDRESSES)
    memory = image(exe)
    for body in (memory[ENTRY:ENTRY + SIZE], restored):
        for case in CASES:
            exercise(memory, body, *case)
    print(f'PASS: {SIZE} exact bytes, {len(refs)} LE sites, {len(CASES)} original and restored neighbor cases')


if __name__ == '__main__':
    main()
