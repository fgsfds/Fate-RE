"""Check inventory-grid hit testing, replacements, and traversal."""

import argparse
from pathlib import Path
from struct import pack, unpack

from check_map_overlay_traversal import DS, STACK, engine, image
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

GRID = DS + 0x3b9d
ORDINARY, HIGHLIGHT, REPLACEMENT = 0x190, 0x17c, 0x186
CASES = (
    (0, 17, 7, 0, (), ORDINARY, 0),
    (16, 0, 7, 0, (), ORDINARY, 0),
    (15, 16, 7, 0, (), HIGHLIGHT, 0),
    (-15, -16, 0, 20, (), HIGHLIGHT, 0),
    (0, 0, 7, 20, ((0, 1, 20), (0, 2, 7), (0, 3, -9)), REPLACEMENT, -9),
    (0, 0, 7, 20, ((0, 1, 20), (0, 3, 7), (0, 2, 99)), HIGHLIGHT, 0),
    (0, 0, 7, 20, ((5, 1, 20), (5, 4, 7), (5, 5, 99)), REPLACEMENT, 99),
)


def seed_inventory(cpu, scroll, cursor_x, cursor_y, held, items):
    cpu.mem_write(GRID, bytes(72))
    for (row, col), item in items.items():
        cpu.mem_write(GRID + 2 * (6 * row + col), pack("<h", item))
    for offset, value in ((0x3e10, scroll), (0x2bf0, cursor_x), (0x2bf2, cursor_y), (0x2bf6, held)):
        cpu.mem_write(DS + offset, pack("<h", value))


def select_cell(memory, dx, dy, item, held, groups, tile, replacement):
    cpu = engine(memory)
    row, col, x, y, scroll = 2, 3, 147, 62, -31
    cpu.reg_write(UC_X86_REG_EBX, col)
    for offset, value in ((0x18, -1), (0x20, x), (0x24, row), (0x28, col), (0x30, -1), (0x34, y)):
        cpu.mem_write(STACK + offset, pack("<i", value))
    seed_inventory(cpu, scroll, x + dx, y + scroll + dy, held, {(row, col): item})
    table = DS + 0x3e14
    cpu.mem_write(table, bytes(96))
    for group, slot, value in groups:
        cpu.mem_write(table + group * 16 + slot * 2, pack("<h", value))
    cpu.emu_start(0x11936, 0x11a6e, count=1500)
    highlighted = tuple(unpack("<i", cpu.mem_read(STACK + off, 4))[0] for off in (0x18, 0x30))
    return (cpu.reg_read(UC_X86_REG_EIP) == 0x11a6e
            and cpu.reg_read(UC_X86_REG_ESP) == STACK
            and cpu.reg_read(UC_X86_REG_EDX) == tile
            and cpu.reg_read(UC_X86_REG_EDI) & 0xffff == replacement & 0xffff
            and unpack("<h", cpu.mem_read(STACK + 0x1c, 2))[0] == item
            and highlighted == ((-1, -1) if tile == ORDINARY else (row, col)))


def traverse_grid(memory, focus_last):
    cpu = engine(memory)
    bounds = (106, 506, 29, 120)
    cpu.mem_write(STACK, pack("<4I", *bounds))
    x0, y0, scroll = 84, 31, 6
    cursor_x = x0 + 5 * 31 if focus_last else -500
    cursor_y = y0 + 5 * 32 + scroll if focus_last else -500
    items = {(0, 0): 400, (3, 1): 8, (5, 5): 9}
    seed_inventory(cpu, scroll, cursor_x, cursor_y, 0, items)

    draw_tile = 0x57181
    cpu.mem_write(draw_tile, b"\xc2\x20\x00")
    calls = []

    def capture(emu, address, size, user):
        args = tuple(emu.reg_read(r) for r in (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        sp = emu.reg_read(UC_X86_REG_ESP)
        calls.append((args, unpack("<9I", emu.mem_read(sp, 36))))

    cpu.hook_add(UC_HOOK_CODE, capture, begin=draw_tile, end=draw_tile)
    cpu.emu_start(0x1190d, 0x11b38, count=8000)
    expected = []
    for row in range(6):
        for col in range(6):
            x, y = (x0 + 31 * col) << 16, (y0 + 32 * row + scroll) << 16
            tile = HIGHLIGHT if focus_last and (row, col) == (5, 5) else ORDINARY
            expected.append(((x, y, 65536, 0), (0x11ab2, tile, 0, 0, 2, *reversed(bounds))))
            if (row, col) in items:
                expected.append(((x, y, 32767, 0), (0x11af3, items[row, col], 0, 0, 2, *reversed(bounds))))
    return (cpu.reg_read(UC_X86_REG_EIP) == 0x11b38
            and cpu.reg_read(UC_X86_REG_ESP) == STACK
            and calls == expected
            and unpack("<h", cpu.mem_read(STACK + 0x24, 2))[0] == 6
            and unpack("<I", cpu.mem_read(STACK + 0x28, 4))[0] == 6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        assert select_cell(memory, *case), case
    for focus_last in (False, True):
        assert traverse_grid(memory, focus_last), focus_last

    for address, was, now, case in ((0x11975, 0x11, 0x10, CASES[2]),
                                    (0x11a5c, 0x86, 0x87, CASES[4])):
        assert memory[address] == was
        altered = memory[:address] + bytes([now]) + memory[address + 1:]
        assert not select_cell(altered, *case), hex(address)
    assert memory[0x11afd] == 31
    wrong_spacing = memory[:0x11afd] + bytes([30]) + memory[0x11afe:]
    assert not traverse_grid(wrong_spacing, False)
    print(f"PASS: {len(CASES) + 2} inventory-grid cases and three mutation controls")


if __name__ == "__main__":
    main()
