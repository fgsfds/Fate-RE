"""Verify overhead-map paired-wall visibility, height and flag decisions."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EFLAGS, UC_X86_REG_ESP,
)

ENTRY, DRAW, SKIP = 0x32871, 0x32921, 0x32b33
COLOR_BRANCH = 0x3293e
WALLS, SECTORS, SHOWN_WALLS = DS + 0x2310a0, DS + 0x27c3a0, DS + 0x1ec920
LISTENER, PLAYER_MODE = DS + 0x3cfa, DS + 0x62f1c
FIRST, PORTAL_SECTOR = 20, 3
Z_HEIGHTS = (-12380, 9710)
CASES = (
    # Pair, visible walls, neighboring heights, wall flags, pair flags, next address.
    (-1, (FIRST,), Z_HEIGHTS, 0, 0, SKIP),
    (27, (), Z_HEIGHTS, 0, 0, SKIP),
    (27, (FIRST, 27), Z_HEIGHTS, 0, 0, SKIP),
    (11, (FIRST, 11), (-12379, 9710), 0, 0, DRAW),
    (27, (FIRST,), (-12380, 9711), 0, 0, DRAW),
    (27, (FIRST,), Z_HEIGHTS, 0, 0, SKIP),
    (27, (FIRST,), Z_HEIGHTS, 0x10, 0, DRAW),
    (27, (FIRST,), Z_HEIGHTS, 0, 0x20, DRAW),
)


def create_cpu(memory):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    return cpu


def portal_transition(memory, case):
    pair, visible, heights, flags, pair_flags, _ = case
    cpu = create_cpu(memory)
    current_wall = WALLS + 32 * FIRST
    cpu.reg_write(UC_X86_REG_EBP, current_wall)
    cpu.mem_write(current_wall + 0xa, pack("<hhh", pair, PORTAL_SECTOR, flags))
    if pair >= 0:
        cpu.mem_write(WALLS + 32 * pair + 0xe, pack("<h", pair_flags))
    cpu.mem_write(SECTORS + 40 * PORTAL_SECTOR + 4, pack("<ii", *heights))
    cpu.mem_write(STACK + 0x28, pack("<i", FIRST))
    cpu.mem_write(STACK + 0x38, pack("<ii", *Z_HEIGHTS))
    masks = bytearray(4)
    for index in visible:
        masks[index // 8] |= 1 << (index % 8)
    cpu.mem_write(SHOWN_WALLS, bytes(masks))
    edges = []

    def stop(emu, address, _, __):
        edges.append(address)
        emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, stop, begin=DRAW, end=DRAW)
    cpu.hook_add(UC_HOOK_CODE, stop, begin=SKIP, end=SKIP)
    cpu.emu_start(ENTRY, 0x329f1, count=100)
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    assert unpack("<i", cpu.mem_read(STACK + 0xa4, 4)) == (pair,)
    assert len(edges) == 1
    return edges[0]


def check_color(memory, mode):
    cpu = create_cpu(memory)
    cpu.mem_write(LISTENER, pack("<h", 9))
    cpu.mem_write(PLAYER_MODE + 9, bytes([mode]))
    cpu.emu_start(DRAW, COLOR_BRANCH, count=16)
    assert cpu.mem_read(STACK + 0xac, 1) == b"\x98"
    assert cpu.reg_read(UC_X86_REG_EAX) == mode
    return bool(cpu.reg_read(UC_X86_REG_EFLAGS) & 0x40)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert portal_transition(memory, case) == case[-1], case
    for mode in (2, 5, 0xff):
        assert check_color(memory, mode) == (mode == 2), mode
    mutations = ((0x328a1, 0x85, 0x39, 3), (0x32919 + 1, 0x30, 0x10, 7))
    for address, old, new, index in mutations:
        assert memory[address] == old
        changed = memory[:address] + bytes([new]) + memory[address + 1:]
        assert portal_transition(changed, CASES[index]) != CASES[index][-1]
    result = {"cases": len(CASES) + 3, "mutations_rejected": len(mutations)}
    args.output.write_text(json.dumps(result) + "\n", encoding="utf-8")
    print(f"PASS: {result['cases']} portal and color cases, {len(mutations)} mutation controls")


if __name__ == "__main__":
    main()
