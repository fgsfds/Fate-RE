"""Check the automap wall vertex before clipping a completed polygon."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_automap_entry import FRAME
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESP

RX, RY, SUCCESSOR = 0x1cd160, 0x1d1160, 0x1c5160
WALL = DS + 0x2310a0 + 32 * 87
INDEX, FIRST = 3, 84
ORIGIN, WINDOW = (313, 719), (5 << 16, 7 << 16, (300 << 16) - 1, (188 << 16) - 1)


def check(memory, vertex, axes, old_flags, remaining, successor):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    ox, oy = ORIGIN
    left, top, right, bottom = WINDOW
    cosine, sine, aspect_cosine, aspect_sine = axes
    for off, value in (
        (0, oy), (4, ox), (0x50, FIRST), (0x54, cosine), (0x58, sine),
        (0x5c, aspect_sine), (0x60, aspect_cosine), (0x64, bottom), (0x68, left),
        (0x6c, top), (0x70, right), (0x80, remaining), (0x84, INDEX),
        (0x8c, WALL), (0x98, old_flags),
    ):
        cpu.mem_write(FRAME + off, pack("<i", value))
    cpu.mem_write(WALL, pack("<iih", *vertex, successor))
    cpu.mem_write(DS + 0x287e90, pack("<i", 320))
    cpu.mem_write(DS + 0x287e8c, pack("<i", 200))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(0x59ef3, 0x5a01c, count=200)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5a01c
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    dx, dy = vertex[0] - ox, vertex[1] - oy
    x = ((dx * sine - dy * cosine) >> 12) + (320 << 15)
    y = ((dy * aspect_sine + dx * aspect_cosine) >> 12) + (200 << 15)
    outer = ((x < left) << 3) | ((x > right) << 2) | ((y < top) << 1) | (y > bottom)
    flags = old_flags | (((outer ^ 15) << 4) | outer)
    for addr, expected in (
        (FRAME + 0x80, remaining - 1), (FRAME + 0x84, INDEX + 1),
        (FRAME + 0x8c, WALL + 32), (FRAME + 0x98, flags),
        (DS + RX + INDEX * 4, x), (DS + RY + INDEX * 4, y),
        (DS + SUCCESSOR + INDEX * 4, successor - FIRST),
    ):
        assert unpack("<i", cpu.mem_read(addr, 4)) == (expected,), (hex(addr), expected)


CASES = (
    ((1000, 2119), (7023, -12566, -9006, 4311), 0x88, 6, 91),
    ((-313, 790), (702311, -1256678, 9639006, 431100), 0, 1, -4),
    ((-393, 4400), (11063223, 9716678, 3639006, 1431100), 0xf0, 2, 90),
    ((306, 729), (81233, 17811, 59006, -31111), 0xc0, 9, 84),
)
MUTATIONS = ((0x59f35, 13), (0x59fd9, 16), (0x5a000, 0x46))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for vector in CASES:
        check(memory, *vector)
    for address, replacement in MUTATIONS:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *CASES[0])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
