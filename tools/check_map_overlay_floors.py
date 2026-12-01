"""Verify the overhead map's mode-specific portal floor filter and color."""

import argparse
import json
from pathlib import Path
from struct import pack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_ESP

ENTRY, DRAW, SKIP = 0x32944, 0x329f1, 0x32b33
WALLS, SECTORS = DS + 0x2310a0, DS + 0x27c3a0
CURRENT, PAIRED = 9, 33
FIRST_WALL, NEXT_WALL = 40, 53
FLAT, LEVEL, OFFSET = (-4000, -4000), (-7000, -4000), (-7000, -4012)
TILE, SHADE = 0x8111, 5
CASES = (
    (FLAT, OFFSET, 0, 0, TILE, SHADE, DRAW),
    (LEVEL, FLAT, 0, 0, 0x111, SHADE, SKIP),
    (LEVEL, LEVEL, 0, 0, TILE, SHADE, SKIP),
    (LEVEL, OFFSET, 0, 0, TILE, SHADE, DRAW),
    (LEVEL, LEVEL, 0, 0x20, TILE, SHADE, DRAW),
    (LEVEL, OFFSET, 0x10, 0, TILE, 7, SKIP),
)
MUTATIONS = ((0x329df, 0xbc, 0xb8, 0), (0x329a2, 0x84, 0x85, 2))


def transition(memory, case):
    current, paired, flags, paired_flags, tile, shade, _ = case
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    wall = WALLS + 32 * FIRST_WALL
    cpu.reg_write(UC_X86_REG_EBP, wall)
    cpu.mem_write(wall + 0xa, pack("<hhh", NEXT_WALL, PAIRED, flags))
    cpu.mem_write(WALLS + 32 * NEXT_WALL + 0xe, pack("<h", paired_flags))
    for index, heights, texture, shading in (
        (CURRENT, current, TILE, SHADE), (PAIRED, paired, tile, shade),
    ):
        sector = SECTORS + 40 * index
        cpu.mem_write(sector + 4, pack("<ii", *heights))
        cpu.mem_write(sector + 24, pack("<H", texture))
        cpu.mem_write(sector + 28, bytes([shading]))
    cpu.mem_write(STACK + 0x74, pack("<I", CURRENT))
    cpu.mem_write(STACK + 0xac, b"\x98")
    edges = []

    def stop(emu, address, _, __):
        edges.append(address)
        emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, stop, begin=DRAW, end=DRAW)
    cpu.hook_add(UC_HOOK_CODE, stop, begin=SKIP, end=SKIP)
    cpu.emu_start(ENTRY, 0x32b40, count=110)
    assert len(edges) == 1
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    assert cpu.mem_read(STACK + 0xac, 1) == (b"\x0c" if edges[0] == DRAW else b"\x98")
    return edges[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert transition(memory, case) == case[-1], case
    for address, old, new, index in MUTATIONS:
        assert memory[address] == old
        changed = memory[:address] + bytes([new]) + memory[address + 1:]
        assert transition(changed, CASES[index]) != CASES[index][-1]
    result = {"cases": len(CASES), "mutations_rejected": len(MUTATIONS)}
    args.output.write_text(json.dumps(result) + "\n", encoding="utf-8")
    print(f"PASS: {len(CASES)} portal floor cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
