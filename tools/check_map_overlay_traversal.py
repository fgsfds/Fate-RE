"""Verify sprite-list advancement and the outer-wall selection and projection."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

OUTER, FRESH, CACHED, SKIP = 0x337cd, 0x33842, 0x338c1, 0x3397e
ITEM, TILE = 21, 143
WALL = DS + 0x2310a0 + 32 * ITEM
CASES = ((-1, True, 23, 26, True, CACHED), (-1, True, 23, 26, False, FRESH),
         (0, True, 23, 26, True, SKIP), (-1, False, 23, 26, True, SKIP),
         (-1, True, 0, 26, True, SKIP), (-1, True, 23, 0, True, SKIP))


def engine(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    return cpu


def advance(memory, next_index):
    cpu = engine(memory)
    cpu.mem_write(STACK + 0x28, pack("<I", ITEM))
    cpu.mem_write(DS + 0x1f9ca0 + 2 * ITEM, pack("<h", next_index))
    cpu.emu_start(0x33752, 0x33762, count=12)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x33762
    assert unpack("<i", cpu.mem_read(STACK + 0x28, 4)) == (next_index,)


def outer_wall(memory, case):
    opposite, visible, width, height, cache_hit, expected = case
    cpu = engine(memory)
    cpu.reg_write(UC_X86_REG_EAX, ITEM)
    cpu.reg_write(UC_X86_REG_EBP, WALL)
    cpu.mem_write(WALL + 0xa, pack("<h", opposite))
    cpu.mem_write(WALL + 0x10, pack("<h", TILE))
    cpu.mem_write(DS + 0x1ec920 + ITEM // 8, bytes([(1 << (ITEM % 8)) if visible else 0]))
    cpu.mem_write(DS + 0x1f2020 + 2 * TILE, pack("<h", width))
    cpu.mem_write(DS + 0x1f4020 + 2 * TILE, pack("<h", height))
    for offset, value in ((0x28, ITEM), (0xa4, ITEM if cache_hit else ITEM-1),
                          (0x94, -327), (0x90, 901), (0x9c, 100)):
        cpu.mem_write(STACK + offset, pack("<i", value))
    reached = []

    def stop(emu, address, _, __):
        reached.append(address)
        emu.emu_stop()

    for destination in (FRESH, CACHED, SKIP):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=destination, end=destination)
    cpu.emu_start(OUTER, 0x339a9, count=85)
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    if reached != [expected]:
        return False
    saved_x, = unpack("<i", cpu.mem_read(STACK + 0x9c, 4))
    return ((saved_x == -327 and cpu.reg_read(UC_X86_REG_EAX) == 901)
            if expected == CACHED else saved_x == 100)



def sector_wall_range(memory, sector_index, first, count):
    cpu = engine(memory)
    cpu.reg_write(UC_X86_REG_EBP, sector_index)
    cpu.mem_write(DS + 0x27c3a0 + sector_index * 40, pack("<hh", first, count))
    cpu.emu_start(0x33790, 0x3398a, count=22)
    word = lambda offset: unpack("<i", cpu.mem_read(STACK + offset, 4))[0]
    return (cpu.reg_read(UC_X86_REG_EIP) == 0x3398a
            and cpu.reg_read(UC_X86_REG_EBP) == DS + 0x2310a0 + first * 32
            and word(0x28) == first and word(0x58) == first + count and word(0xa4) == -1)


def outer_wall_line(memory, point_id, point, camera):
    cpu = engine(memory)
    cpu.reg_write(UC_X86_REG_EBP, WALL)
    cpu.mem_write(WALL + 8, pack("<h", point_id))
    cpu.mem_write(DS + 0x2310a0 + point_id * 32, pack("<ii", *point))
    x_basis, y_basis = (25714, -15233), (-18323, 21613)
    width, height = 320, 200
    first_x, first_y = -327, 902
    for offset, value in ((8, camera[1]), (12, camera[0]),
                          (0x80, y_basis[0]), (0x84, y_basis[1]),
                          (0x88, x_basis[0]), (0x8c, x_basis[1]),
                          (0x9c, first_x), (0xa0, first_y)):
        cpu.mem_write(STACK + offset, pack("<i", value))
    cpu.mem_write(DS + 0x287e90, pack("<i", width))
    cpu.mem_write(DS + 0x287e8c, pack("<i", height))
    cpu.emu_start(0x338c8, 0x33979, count=72)
    dx, dy = point[0] - camera[0], point[1] - camera[1]
    second_x = ((dx * x_basis[1] - dy * x_basis[0]) >> 16) + (width << 11)
    second_y = ((dx * y_basis[0] + dy * y_basis[1]) >> 16) + (height << 11)
    args = tuple(cpu.reg_read(r) for r in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
    return (cpu.reg_read(UC_X86_REG_EIP) == 0x33979
            and cpu.reg_read(UC_X86_REG_ESP) == STACK - 4
            and unpack("<i", cpu.mem_read(STACK - 4, 4))[0] == 24
            and args == tuple(x & 0xffffffff for x in (first_x, first_y, second_x, second_y))
            and unpack("<i", cpu.mem_read(STACK + 0xa4, 4))[0] == point_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for index in (32, -1):
        advance(memory, index)
    for case in CASES:
        assert outer_wall(memory, case), case
    ranges = ((0, 0, 1), (17, 141, 0), (39, 61, 128))
    lines = ((3, (1231, -1875), (-31, 83)), (192, (-9177, 402), (108, -1921)))
    for case in ranges:
        assert sector_wall_range(memory, *case), case
    for case in lines:
        assert outer_wall_line(memory, *case), case
    mutations = ((0x337e3, 7, 3), (0x33822, 0xa4, 0xa8))
    for address, old, new in mutations:
        assert memory[address] == old
        altered = memory[:address] + bytes([new]) + memory[address+1:]
        assert not outer_wall(altered, CASES[0]), f"accepted mutation at {address:#x}"
    assert memory[0x33955] == 24
    wrong_color = memory[:0x33955] + bytes([25]) + memory[0x33956:]
    assert not outer_wall_line(wrong_color, *lines[0]), "accepted wrong outer-wall color"
    assert memory[0x337a3] == 0xa2
    wrong_range = memory[:0x337a3] + bytes([0xa0]) + memory[0x337a4:]
    assert not sector_wall_range(wrong_range, *ranges[1]), "accepted the wrong wall-count reference"
    cases = len(CASES) + 2 + len(ranges) + len(lines)
    controls = len(mutations) + 2
    args.output.write_text(json.dumps({"cases": cases, "mutations_rejected": controls}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {cases} traversal cases and {controls} mutation controls")


if __name__ == "__main__":
    main()
