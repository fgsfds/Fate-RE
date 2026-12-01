"""Verify sprite-list advancement and the outer-wall visibility and cache checks."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP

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
    mutations = ((0x337e3, 7, 3), (0x33822, 0xa4, 0xa8))
    for address, old, new in mutations:
        assert memory[address] == old
        altered = memory[:address] + bytes([new]) + memory[address+1:]
        assert not outer_wall(altered, CASES[0]), f"accepted mutation at {address:#x}"
    args.output.write_text(json.dumps({"cases": len(CASES)+2, "mutations_rejected": len(mutations)}) + "\n",
                           encoding="utf-8")
    print(f"PASS: {len(CASES)+2} traversal cases and {len(mutations)} mutation controls")


if __name__ == "__main__":
    main()
