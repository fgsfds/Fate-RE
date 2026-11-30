"""Check hitscan face sprite traversal, projection, clipping, and hit output."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESP

BEGIN, END = 0x5175d, 0x51fa4
FRAME, OUTPUTS = STACK - 0x8c, 0x3e0000
SPRITES, HEAD, NEXT, WIDTH, HEIGHT, ANIMATION = (
    DS + offset for offset in (0x2040a0, 0x28891e, 0x1f9ca0, 0x1f2020, 0x1f4020, 0x1ed3a0)
)
SECTOR, FIRST, SECOND, TILE = 17, 19, 22, 61
ORIGIN, RAY = (-40, 9, 1460), (100, 0, 20)
TILE_WIDTH, TILE_HEIGHT, REPEAT = 32, 32, 4
STANDARD = (1500, 0x100, 0)
CASES = (
    (((60, 13, *STANDARD),), (100, 20)),
    (((60, 13, 1460, 0, 0),), (100, 20)),
    (((-50, 9, *STANDARD),), (100, 20)),
    (((60, 22, *STANDARD),), (100, 20)),
    (((60, 12, 1790, 0x100, 0),), (100, 20)),
    (((60, 13, 1460, 0x180, 1),), (100, 20)),
    (((60, 13, 1455, 0x100, -2),), (100, 20)),
    (((60, 13, *STANDARD),), (10, 9)),
    (((60, 13, *STANDARD),), (60, 9)),
    (((60, 13, *STANDARD), (20, 9, *STANDARD)), (100, 20)),
    ((), (100, 20)),
)
MUTATIONS = (
    (0x51784, 2, 0), (0x517f2, 0x8f, 0), (0x51843, 0x40, 5),
    (0x51861, 0, 6), (0x51915, 5, 3), (0x5199c, 0x8d, 8),
)


def trunc_div(numerator, denominator):
    return (abs(numerator) // denominator) * (-1 if numerator < 0 else 1)


def expected_hit(sprites, best):
    ox, oy, oz = ORIGIN
    vx, vy, vz = RAY
    norm = vx * vx + vy * vy
    best_outputs = (-1, -1, -1, *best, -77)
    distance = abs(best[0] - ox) + abs(best[1] - oy)
    for index, (sx, sy, sz, flags, animation) in zip((FIRST, SECOND), sprites):
        dot = (sx - ox) * vx + (sy - oy) * vy
        if not flags & 0x100 or dot <= 0:
            continue
        z = oz + trunc_div(vz * dot, norm)
        height = REPEAT * TILE_HEIGHT * 4
        bottom = sz + (height // 2 if flags & 0x80 else 0) - animation * REPEAT * 4
        if not bottom - height <= z <= bottom:
            continue
        cross = (sy - oy) * vx - (sx - ox) * vy
        tx, ty = trunc_div(vx * cross, norm), trunc_div(vy * cross, norm)
        if tx * tx + ty * ty > (REPEAT * TILE_WIDTH) ** 2 >> 7:
            continue
        x, y = ox + trunc_div(vx * dot, norm), oy + trunc_div(vy * dot, norm)
        candidate = abs(x - ox) + abs(y - oy)
        if candidate <= distance:
            best_outputs = (SECTOR, -1, index, x, y, z)
            distance = candidate
    return best_outputs


def check(memory, sprites, best):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xb4)
    for offset, value in ((0, ORIGIN[2]), (4, ORIGIN[1]), (8, ORIGIN[0]),
                          (0x74, SECTOR), (0x78, 1), (0x90, RAY[0]),
                          (0x94, RAY[1]), (0x98, RAY[2])):
        pack_into("<i", frame, offset, value)
    for i in range(6):
        pack_into("<I", frame, 0x9c + i * 4, OUTPUTS + i * 4)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(OUTPUTS, pack("<6i", -1, -1, -1, *best, -77))
    cpu.mem_write(HEAD + 2 * SECTOR, pack("<h", FIRST if sprites else -1))
    cpu.mem_write(WIDTH + 2 * TILE, pack("<h", TILE_WIDTH))
    cpu.mem_write(HEIGHT + 2 * TILE, pack("<h", TILE_HEIGHT))
    for offset, (sx, sy, sz, flags, animation) in enumerate(sprites):
        index = (FIRST, SECOND)[offset]
        record = bytearray(44)
        pack_into("<3i2h", record, 0, sx, sy, sz, flags, TILE)
        record[0x14:0x16] = bytes((REPEAT, REPEAT))
        cpu.mem_write(SPRITES + 44 * index, bytes(record))
        cpu.mem_write(ANIMATION + 4 * TILE, pack("<I", (animation & 0xff) << 16))
        cpu.mem_write(NEXT + 2 * index, pack("<h", SECOND if offset == 0 and len(sprites) > 1 else -1))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(BEGIN, END, count=1000)
    actual = unpack("<h2xh2xh2x3i", cpu.mem_read(OUTPUTS, 24))
    expected = expected_hit(sprites, best)
    assert actual == expected, (sprites, actual, expected)
    assert cpu.reg_read(UC_X86_REG_EIP) == END and cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert unpack("<2i", cpu.mem_read(FRAME + 0x78, 8)) == (1, 1)
    assert unpack("<i", cpu.mem_read(FRAME + 0x64, 4)) == (-1,)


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
