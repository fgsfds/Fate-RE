"""Check hitscan floor-sprite projection, sidedness, and quad containment."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

ENTRY, EXIT = 0x51bd4, 0x51f84
FRAME, OUTPUTS = STACK - 0x8c, 0x3e0000
SPRITES, SINE, WIDTH, HEIGHT, ANIM = (
    DS + n for n in (0x2040a0, 0x2300a0, 0x1f2020, 0x1f4020, 0x1ed3a0)
)
SPRITE, SECTOR, TILE = 19, 17, 61
ORIGIN, RAY = (-40, 9, 1460), (10, 0, 20)
TILE_WIDTH, TILE_HEIGHT = 32, 32
REPEAT_X, REPEAT_Y = 4, 6
BEST, NEAR = (400, 50), (-36, 11)
SINES = {0: 0, 256: 11585, 512: 16384, 768: 11585, 1024: 0, 1536: -16384}
CASES = (
    (0, 0, (-20, 9, 1500), (0, 0), (0, 0), RAY, BEST),
    (0, 0, (15, 9, 1500), (0, 0), (0, 0), RAY, BEST),
    (0, 0, (-20, 9, 1500), (0, 0), (0, 0), (10, 0, 0), BEST),
    (0, 0, (-20, 9, 1500), (0, 0), (0, 0), (10, 0, -20), BEST),
    (0x40, 0, (-20, 9, 1500), (0, 0), (0, 0), RAY, BEST),
    (0x48, 0, (-20, 9, 1500), (0, 0), (0, 0), RAY, BEST),
    (0x48, 0, (-20, 9, 1420), (0, 0), (0, 0), (10, 0, -20), BEST),
    (0, 512, (-20, 9, 1500), (0, 0), (0, 0), RAY, NEAR),
    (0, 0, (-40, 9, 1500), (1, 5), (-2, -3), RAY, BEST),
    (8, 0, (-40, 9, 1500), (1, 5), (-2, -3), RAY, BEST),
    (0, 512, (-20, -11, 1500), (0, 0), (0, 0), RAY, BEST),
    (0, 256, (-20, 9, 1500), (0, 0), (0, 0), RAY, BEST),
    (0, 256, (5, 34, 1500), (0, 0), (0, 0), RAY, BEST),
)
MUTATIONS = ((0x51bdc, 0xc9, 0), (0x51bfe, 0x80, 5), (0x51d55, 0x14, 8), (0x51f33, 0x75, 11))


def trunc_div(numerator, denominator):
    negative = (numerator < 0) != (denominator < 0)
    return (abs(numerator) // abs(denominator)) * (-1 if negative else 1)


def hit(extra_flags, angle, center, offset, animation, ray, best, before):
    cx, cy, cz = center
    ox, oy, oz = ORIGIN
    vx, vy, vz = ray
    diff = cz - oz
    if not vz or (diff ^ vz) < 0:
        return before
    if extra_flags & 0x40 and ((oz > cz) == (not extra_flags & 8)):
        return before
    px, py = ox + trunc_div(vx * diff, vz), oy + trunc_div(vy * diff, vz)
    if abs(px - ox) + abs(py - oy) > abs(best[0] - ox) + abs(best[1] - oy):
        return before

    xoff = (offset[0] + animation[0]) * (-1 if extra_flags & 4 else 1)
    yoff = (offset[1] + animation[1]) * (-1 if extra_flags & 8 else 1)
    wx, wy = TILE_WIDTH * REPEAT_X, TILE_HEIGHT * REPEAT_Y
    a, b = (TILE_WIDTH // 2 + xoff) * REPEAT_X, (TILE_HEIGHT // 2 + yoff) * REPEAT_Y
    sine = SINES[angle]
    cosine = SINES[(angle + 512) & 2047]
    x0 = cx + ((sine * a + cosine * b) >> 16)
    y0 = cy + ((sine * b - cosine * a) >> 16)
    x1, y1 = x0 - (sine * wx >> 16), y0 + (cosine * wx >> 16)
    dx, dy = cosine * wy >> 16, sine * wy >> 16
    corners = ((x0, y0), (x1, y1), (x1 - dx, y1 - dy), (x0 - dx, y0 - dy))
    crosses = [(x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)
               for (x1, y1), (x2, y2) in zip(corners, (*corners[1:], corners[0]))]
    if all(value > 0 for value in crosses) or all(value < 0 for value in crosses):
        return SECTOR, -1, SPRITE, px, py, cz
    return before


def check(memory, extra_flags, angle, center, offset, animation, ray, best):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    flags = 0x120 | extra_flags
    frame = bytearray(0xb4)
    for pos, value in (
        (0, ORIGIN[2]), (4, ORIGIN[1]), (8, ORIGIN[0]), (0x5c, center[2]),
        (0x60, flags), (0x64, SPRITE), (0x6c, center[0]), (0x74, SECTOR),
        (0x90, ray[0]), (0x94, ray[1]), (0x98, ray[2]),
    ):
        pack_into("<i", frame, pos, value)
    for i in range(6):
        pack_into("<I", frame, 0x9c + i * 4, OUTPUTS + i * 4)
    cpu.mem_write(FRAME, bytes(frame))
    before = (-1, 7, 27, *best, -77)
    cpu.mem_write(OUTPUTS, pack("<6i", *before))
    record = bytearray(44)
    pack_into("<3i2h", record, 0, *center, flags, TILE)
    pack_into("<2B2b", record, 0x14, REPEAT_X, REPEAT_Y, *offset)
    pack_into("<h", record, 0x1c, angle)
    target = SPRITES + 44 * SPRITE
    cpu.mem_write(target, bytes(record))
    cpu.mem_write(WIDTH + 2 * TILE, pack("<h", TILE_WIDTH))
    cpu.mem_write(HEIGHT + 2 * TILE, pack("<h", TILE_HEIGHT))
    for index, sine in SINES.items():
        cpu.mem_write(SINE + 2 * index, pack("<h", sine))
    xoff, yoff = animation
    cpu.mem_write(ANIM + 4 * TILE, pack("<I", ((xoff & 255) << 8) | ((yoff & 255) << 16)))
    for reg, value in ((UC_X86_REG_ESP, FRAME), (UC_X86_REG_ESI, target), (UC_X86_REG_EBP, center[1])):
        cpu.reg_write(reg, value)
    cpu.emu_start(ENTRY, EXIT, count=1000)
    expected = hit(extra_flags, angle, center, offset, animation, ray, best, before)
    actual = unpack("<h2xh2xh2x3i", cpu.mem_read(OUTPUTS, 24))
    assert actual == expected, (actual, expected, center, offset)
    assert cpu.reg_read(UC_X86_REG_EIP) == EXIT and cpu.reg_read(UC_X86_REG_ESP) == FRAME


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
