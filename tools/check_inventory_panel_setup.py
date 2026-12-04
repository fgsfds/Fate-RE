"""Check inventory-panel bounds, the background draw and occupied-row mask."""

import argparse
from pathlib import Path
from struct import pack, unpack

from check_map_overlay_traversal import DS, STACK, engine, image
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

DRAW_TILE = 0x57181
GRID = DS + 0x3b9d
OCCUPIED_ROWS = DS + 0x7f87c
SETUP, SCROLL_SETUP = 0x11631, 0x1178f

CASES = (
    (640, (106, 506, 29, 120), ((0, 0, 1), (5, 5, -1)), 0x21),
    (400, (88, 316, 24, 75), (), 0),
    (360, (79, 285, 22, 68), tuple((r, r, 6) for r in range(6)), 0x3f),
    (320, (44, 253, 12, 60), ((2, 0, -3), (2, 3, 400), (4, 2, 2)), 0x14),
)


def setup_panel(memory, width, bounds, cells, mask):
    cpu = engine(memory)
    left, top, bottom = 17, 13, 199
    right = left + width - 1
    for addr, value in ((0x286b90, bottom), (0x286b94, top), (0x286b98, right), (0x286b9c, left)):
        cpu.mem_write(DS + addr, pack("<I", value))
    cpu.mem_write(GRID, bytes(72))
    cpu.mem_write(OCCUPIED_ROWS, b"\xff")
    for row, column, item in cells:
        cpu.mem_write(GRID + 2 * (6*row + column), pack("<h", item))
    cpu.mem_write(STACK, bytes([0xa5]) * 0x38)
    # The original renderer pops eight dwords. Record its arguments, then
    # execute only the same stack cleanup so the panel can scan the grid.
    cpu.mem_write(DRAW_TILE, b"\xc2\x20\x00")
    calls = []

    def capture(emu, address, size, user):
        registers = tuple(emu.reg_read(r) for r in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX,
        ))
        sp = emu.reg_read(UC_X86_REG_ESP)
        words = unpack("<9I", emu.mem_read(sp, 36))
        calls.append((registers, words))

    cpu.hook_add(UC_HOOK_CODE, capture, begin=DRAW_TILE, end=DRAW_TILE)
    cpu.emu_start(SETUP, SCROLL_SETUP, count=900)
    return (cpu.reg_read(UC_X86_REG_EIP) == SCROLL_SETUP
            and cpu.reg_read(UC_X86_REG_ESP) == STACK
            and calls == [((61 << 16, 4 << 16, 65536, 0),
                           (0x1172a, 0x82d, 0, 0, 18, left, top, right, bottom))]
            and unpack("<4I", cpu.mem_read(STACK, 16)) == bounds
            and unpack("<I", cpu.mem_read(STACK + 0x14, 4))[0] == 0
            and unpack("<h", cpu.mem_read(STACK + 0x24, 2))[0] == 6
            and cpu.mem_read(OCCUPIED_ROWS, 1)[0] == mask)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert setup_panel(memory, *case), case
    for offset, was, now in ((0x1166c, 0x1c, 0x14), (0x11769, 0xe0, 0xe8)):
        assert memory[offset] == was
        altered = memory[:offset] + bytes([now]) + memory[offset+1:]
        assert not setup_panel(altered, *CASES[0]), hex(offset)
    print(f"PASS: {len(CASES)} inventory-panel cases and two mutation controls")


if __name__ == "__main__":
    main()
