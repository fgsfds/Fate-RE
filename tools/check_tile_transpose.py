"""Verify the tile transpose and the register frame shared by both exits."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn import x86_const as x86

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

ENTRY, SIZE = 0x5d5a2, 180
STACK, STOP, PIXELS = 0x3ff000, 0x3fff00, 0x380001
SAVED = (x86.UC_X86_REG_EBX, x86.UC_X86_REG_ECX, x86.UC_X86_REG_EDX,
         x86.UC_X86_REG_ESI, x86.UC_X86_REG_EDI, x86.UC_X86_REG_EBP)
CASES = [(n, n) for n in (0, 1, 2, 3, 4, 5, 8, 17, 32)] + [(3, 4), (8, 1)]


def exercise(code, mapped, width, height):
    tile = 13
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(ENTRY, code)
    # Execute the two shared cleanup fragments from the original image.
    for start, size in ((0x4d6c2, 8), (0x4abbe, 7)):
        cpu.mem_write(start, bytes(mapped[start:start + size]))
    cpu.mem_write(DS + 0x1f2020 + tile * 2, pack('<h', width))
    cpu.mem_write(DS + 0x1f4020 + tile * 2, pack('<h', height))
    cpu.mem_write(DS + 0x1ffca0 + tile * 4, pack('<I', PIXELS))
    pixels = bytes((i * 73 + i // 11) & 255 for i in range(width * height))
    guard = b'\xa5' * 64
    cpu.mem_write(PIXELS - 64, guard + pixels + guard)
    cpu.mem_write(STACK, pack('<I', STOP) + guard)
    cpu.reg_write(x86.UC_X86_REG_ESP, STACK)
    cpu.reg_write(x86.UC_X86_REG_EAX, 0xabcd0000 | tile)
    for reg in SAVED:
        cpu.reg_write(reg, 0x50000000 + reg)
    cpu.emu_start(ENTRY, STOP, count=50000)
    assert cpu.reg_read(x86.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(x86.UC_X86_REG_ESP) == STACK + 4
    assert cpu.mem_read(STACK + 4, 64) == guard
    for reg in SAVED:
        assert cpu.reg_read(reg) == 0x50000000 + reg
    expected = pixels
    if width == height:
        expected = bytes(pixels[x * width + y] for y in range(height) for x in range(width))
    assert cpu.mem_read(PIXELS - 64, len(pixels) + 128) == guard + expected + guard, (width, height)


def check(exe, obj):
    def bind(values):
        return bind_leaf_details(obj, 'squarerotatetile_', values, address=ENTRY, functions=FUNCTION_ADDRESSES)

    raw, refs = bind(DATA_OFFSETS)
    assert len(raw) == SIZE and raw == exe[ENTRY + 0x25600:ENTRY + 0x25600 + SIZE]
    assert len(refs) == 3
    verify_leaf_relocations(raw, refs, read_le_fixups(exe)['pointers'], ENTRY)
    loaded, _ = bind({key: value + DS for key, value in DATA_OFFSETS.items()})
    mapped = image(exe)
    for code in (bytes(mapped[ENTRY:ENTRY + SIZE]), loaded):
        for width, height in CASES:
            exercise(code, mapped, width, height)
    print(f'PASS: {SIZE} exact bytes, 3 LE sites, {len(CASES)} original and restored tiles')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('obj', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.obj.read_bytes())
