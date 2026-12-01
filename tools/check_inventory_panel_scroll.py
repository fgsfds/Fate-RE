"""Check inventory-panel arrow draws and scrolling limits."""

import argparse
from pathlib import Path
from struct import pack, unpack

from check_map_overlay_traversal import DS, STACK, engine, image
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

DRAW_TILE = 0x57181
SCROLL_SETUP, GRID_START = 0x1178f, 0x1190d
SCROLL, SCROLL_ROW, ROW_MASK = DS + 0x3e10, DS + 0x7f877, DS + 0x7f87c
CASES = (
    (-92, 0x21, 91, 1, -90),
    (68, 0x20, 91, 1, 68),
    (67, 0x04, 91, 3, 68),
    (-91, 0x21, 110, 3, -92),
    (20, 0x3f, 110, 4, 12),
    (0, 0, 70, 2, 0),
    (20, 0x02, 54, 1, 20),
)


def scroll_panel(memory, scroll, mask, cursor_y, step, expected_scroll):
    cpu = engine(memory)
    left, top, bottom, right = 17, 13, 199, 416
    for offset, value in ((0x286b90, bottom), (0x286b94, top), (0x286b98, right), (0x286b9c, left)):
        cpu.mem_write(DS + offset, pack("<I", value))
    for address, value in ((SCROLL, scroll), (DS + 0x7a994, step), (DS + 0x2bf2, cursor_y)):
        cpu.mem_write(address, pack("<h", value))
    cpu.mem_write(SCROLL_ROW, b"\xff")
    cpu.mem_write(ROW_MASK, bytes([mask]))
    cpu.mem_write(STACK + 0x14, pack("<I", 0))
    cpu.reg_write(UC_X86_REG_ESI, 0)
    # The tile renderer is stubbed at its entry with the same stack cleanup.
    cpu.mem_write(DRAW_TILE, b"\xc2\x20\x00")
    calls = []

    def capture(emu, address, size, user):
        args = tuple(emu.reg_read(r) for r in (
            UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX,
        ))
        sp = emu.reg_read(UC_X86_REG_ESP)
        calls.append((args, unpack("<9I", emu.mem_read(sp, 36))))

    cpu.hook_add(UC_HOOK_CODE, capture, begin=DRAW_TILE, end=DRAW_TILE)
    cpu.emu_start(SCROLL_SETUP, GRID_START, count=180)

    row = abs((scroll + 92)//5 - 32)//6
    bit = 1 << row
    others = mask & ~bit
    expected_calls = []
    if row and others << row > 1:
        expected_calls.append(((152 << 16, 4 << 16, 65536, 0),
                               (0x11853, 0x17d, 0, 0, 18, left, top, right, bottom)))
    if others > bit:
        expected_calls.append(((152 << 16, 45 << 16, 65536, 0),
                               (0x11897, 0x17e, 0, 0, 18, left, top, right, bottom)))
    return (cpu.reg_read(UC_X86_REG_EIP) == GRID_START
            and cpu.reg_read(UC_X86_REG_ESP) == STACK
            and calls == expected_calls
            and cpu.mem_read(SCROLL_ROW, 1)[0] == row
            and unpack("<h", cpu.mem_read(SCROLL, 2))[0] == expected_scroll)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert scroll_panel(memory, *case), case
    for offset, was, now, case in ((0x118d7, 0x44, 0x43, CASES[2]),
                                    (0x11843, 0x7d, 0x7e, CASES[0])):
        assert memory[offset] == was
        altered = memory[:offset] + bytes([now]) + memory[offset+1:]
        assert not scroll_panel(altered, *case), hex(offset)
    print(f"PASS: {len(CASES)} inventory scroll cases and two mutation controls")


if __name__ == "__main__":
    main()
