"""Check automap viewport setup and fixed-point view axes."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

BEGIN, END = 0x59d2c, 0x5a747
FRAME = STACK - 0xa8
BITMAP, SINTABLE = 0x1ecd20, 0x2300a0
CASES = (
    ((5, 8, 315, 193), 33, 390, 513, 9123, -8432, 75001),
    ((0, 0, 319, 199), 32, 128, -271, -11127, 1641, 65536),
    ((20, 32, 20, 32), 0, 2048, 2047, 0, -128, 55424),
    ((-4, -1, 3, 7), 1, 179, 0, -901, 1500, 131013),
)
MUTATIONS = ((0x59d5a, 0x48), (0x59d72, 30), (0x59da4, 0x48), (0x59de1, 27))


def check(memory, viewport, count, zoom, angle, cosine, sine, aspect):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    left, top, right, bottom = viewport
    for off, value in (
        (0x286b9c, left), (0x286b94, top), (0x286b98, right), (0x286b90, bottom),
        (0x14010, 17), (0x1400c, 12345), (0x14004, 0), (0x287e7c, aspect),
    ):
        cpu.mem_write(DS + off, pack("<i", value))
    cpu.mem_write(DS + 0x289154, pack("<h", count))
    cpu.mem_write(DS + BITMAP, b"\xb5" * 16)
    cpu.mem_write(DS + SINTABLE + 2 * ((0x600 - angle) & 2047), pack("<h", cosine))
    cpu.mem_write(DS + SINTABLE + 2 * ((0x800 - angle) & 2047), pack("<h", sine))
    cpu.mem_write(FRAME, b"\x7a" * (STACK - FRAME))
    for register, value in (
        (UC_X86_REG_EAX, 413), (UC_X86_REG_EDX, 709), (UC_X86_REG_EBX, zoom),
        (UC_X86_REG_ECX, angle & 0xffff), (UC_X86_REG_ESP, STACK),
    ):
        cpu.reg_write(register, value)
    cpu.emu_start(BEGIN, END, count=1000)
    assert cpu.reg_read(UC_X86_REG_EIP) == END
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME

    def word(address):
        return unpack("<i", cpu.mem_read(address, 4))[0]

    assert word(DS + 0x14010) == 0
    assert word(DS + 0x1400c) == 12345 + (bottom - top + 1) * (right - left + 1)
    cleared = ((count + 31) // 32) * 4
    assert cpu.mem_read(DS + BITMAP, 16) == bytes(cleared) + b"\xb5" * (16 - cleared)

    def inverse(component):
        magnitude = (abs(component) << 28) // (zoom << 8)
        return -magnitude if component < 0 else magnitude

    for off, expected in (
        (0, 709), (4, 413), (0x48, inverse(sine)), (0x4c, inverse(cosine)),
        (0x54, cosine * zoom), (0x58, sine * zoom),
        (0x5c, (sine * zoom * aspect) >> 16), (0x60, (cosine * zoom * aspect) >> 16),
        (0x64, ((bottom + 1) << 16) - 1), (0x68, left << 16),
        (0x6c, top << 16), (0x70, ((right + 1) << 16) - 1),
        (0x74, DS + 0x27c3a0), (0x78, 0), (0x88, 0),
    ):
        assert word(FRAME + off) == expected, (hex(off), word(FRAME + off), expected)

def check_sector(memory, index, mask, first_wall, wall_count):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    sector = DS + 0x27c3a0 + index * 40
    cpu.mem_write(DS + 0x1ec6a0 + (index >> 3), bytes([mask]))
    cpu.mem_write(DS + 0x14029, bytes(1 << bit for bit in range(8)))
    cpu.mem_write(sector, pack("<hh", first_wall, wall_count))
    cpu.mem_write(FRAME, b"\x7a" * (STACK - FRAME))
    cpu.mem_write(FRAME + 0x74, pack("<I", sector))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_ESI, index)
    stop = 0x5a01c if mask & (1 << (index & 7)) else 0x5a733
    alternate = 0x5a733 if stop == 0x5a01c else 0x5a01c
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                 begin=alternate, end=alternate)
    cpu.emu_start(0x59e8a, stop, count=100)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    if stop == 0x5a01c:
        for off, value in ((0x50, first_wall), (0x80, wall_count), (0x84, 0),
                           (0x8c, DS + 0x2310a0 + first_wall * 32), (0x98, 0)):
            assert unpack("<i", cpu.mem_read(FRAME + off, 4)) == (value,)


SECTORS = ((13, 0x20, 345, 12), (13, 0xdf, 7, 0),
           (16, 1, 50, 24), (7, 128, -2, 9))
SECTOR_MUTATIONS = ((0x59ea9, 0x90), (0x59ed6, 6))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        check(memory, *case)
    for address, replacement in MUTATIONS:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *CASES[0])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    for case in SECTORS:
        check_sector(memory, *case)
    for address, replacement in SECTOR_MUTATIONS:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check_sector(bytes(changed), *SECTORS[0])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES) + len(SECTORS),
                             mutations=len(MUTATIONS) + len(SECTOR_MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
