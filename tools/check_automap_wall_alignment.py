"""Verify the aligned automap wall basis, slope normalization, and early exit."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_automap_entry import FRAME
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP

BEGIN, END, SKIP = 0x5a2e2, 0x5a516, 0x5a733
CASES = ((81, 119, -73, 31301, 27204), (-442, 2739, 837, 34987, 26617),
         (72, -3, 0, 0, 31298), (6, -9, -125, 38000, 21290))
MUTATIONS = ((0x5a2e8, 4, 0), (0x5a36d, 17, 0), (0x5a4a0, 2, 1))
X1, X2, Y1, Y2 = 0x286a80, 0x286a4c, 0x286a50, 0x286a58
ORIGIN_X, ORIGIN_Y = 0x286ad0, 0x286ad4


def root_index(value):
    exponent = max(0, pack("<f", value)[3] - 0x44)
    return value >> (exponent * 2), exponent


def check(memory, dx, dy, heinum, wall_root, slope_root):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    first_wall, second_wall, sector = 31, 7, 17
    wall = DS + 0x2310a0
    x, y = 4197, -7291
    cosine, sine = -37011, 91823
    rx, ry, width, height = 8245417, -2810923, 401, 303
    for off, value in ((0x3c, ry), (0x44, rx), (0x48, sine), (0x4c, cosine),
                       (0x50, first_wall), (0x78, sector)):
        cpu.mem_write(FRAME + off, pack("<i", value))
    cpu.mem_write(wall + first_wall * 32, pack("<iih", x, y, second_wall))
    cpu.mem_write(wall + second_wall * 32, pack("<ii", x + dx, y + dy))
    cpu.mem_write(DS + 0x27c3a0 + sector * 40 + 0x1a, pack("<h", heinum))
    cpu.mem_write(DS + 0x287e90, pack("<i", width))
    cpu.mem_write(DS + 0x287e8c, pack("<i", height))
    for off in (X1, X2, Y1, Y2, ORIGIN_X, ORIGIN_Y):
        cpu.mem_write(DS + off, pack("<i", -707))
    index, exponent = root_index(dx * dx + dy * dy)
    slope_index, slope_exp = root_index(heinum * heinum + (1 << 24))
    assert index != slope_index
    cpu.mem_write(DS + 0x1dfa60 + 2 * index, pack("<H", wall_root))
    cpu.mem_write(DS + 0x1dfa60 + 2 * slope_index, pack("<H", slope_root))
    length = (wall_root << exponent) >> 10
    slope = (slope_root << slope_exp) >> 10
    stop, alternate = (END, SKIP) if length else (SKIP, END)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                 begin=alternate, end=alternate)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(BEGIN, stop, count=2500)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    if length:
        reciprocal = 0x100000 // length
        ax = ((dx * cosine + dy * sine) >> 10) * reciprocal >> 10
        ay = ((dx * sine - dy * cosine) >> 10) * reciprocal >> 10
        cx, cy = (rx >> 8) - (width << 7), (ry >> 8) - (height << 7)
        px = (-cy * ax - cx * ay) >> 28
        py = ((-cx * ax + cy * ay) >> 28) * slope >> 12
        for off, value in ((X1, ax), (Y1, ay), (X2, (-ax * slope) >> 12), (Y2, -ay),
                           (ORIGIN_X, px), (ORIGIN_Y, py)):
            assert unpack("<i", cpu.mem_read(DS + off, 4)) == (value,), hex(off)
        assert cpu.reg_read(UC_X86_REG_EAX) == ((-ay * slope) >> 12) & 0xffffffff
    else:
        for off in (X1, X2, Y1, Y2, ORIGIN_X, ORIGIN_Y):
            assert unpack("<i", cpu.mem_read(DS + off, 4)) == (-707,)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        check(memory, *case)
    for address, replacement, witness in MUTATIONS:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
