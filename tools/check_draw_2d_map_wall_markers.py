"""Check 2D-map editor marker colors, VGA mask writes and outline order."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_draw_2d_map_visibility import WALLS, SHOW
from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE, UC_HOOK_INSN, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_INS_OUT, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

CASES = (
    (0, -1, 0, 0, 0, -11, 20, 0),
    (4, 4, 0, 2, 0, 12, -4, 37),
    (13, 2, 1, 2, 1, 4, 10, 4096),
    (5, 2, 1, 2, 0, 1, 8, 16),
)
VGA, PORT = 0xa0000, 0x3ce


def draw_marker(memory, index, selected, selection_mode, clock, visible, x, y, page):
    cpu = engine(memory)
    frame = bytearray(0x50)
    frame[0x24:0x30] = pack("<Iii", index, x, y)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(DS + 0x287e74, bytes([clock]))
    cpu.mem_write(DS + 0x289142, pack("<h", selected))
    cpu.mem_write(DS + 0x28913a, pack("<h", selection_mode))
    cpu.mem_write(DS + 0x286a74, pack("<I", page))
    bits = bytearray(2)
    bits[index // 8] = visible << (index % 8)
    cpu.mem_write(DS + SHOW, bytes(bits))
    cpu.mem_write(DS + 0x14029, bytes([1 << bit for bit in range(8)]))
    wall = DS + WALLS + index * 32
    cpu.reg_write(UC_X86_REG_ESI, wall)
    ports, reads, writes = [], [], []

    def out(_emu, port, size, value, _user):
        ports.append((port, size, value))

    def read(_emu, _access, address, size, _value, _user):
        reads.append((address, size))

    def write(_emu, _access, address, size, value, _user):
        writes.append((address, size, value))

    cpu.hook_add(UC_HOOK_INSN, out, None, 1, 0, UC_X86_INS_OUT)
    cpu.hook_add(UC_HOOK_MEM_READ, read, begin=VGA, end=VGA + 0xffff)
    cpu.hook_add(UC_HOOK_MEM_WRITE, write, begin=VGA, end=VGA + 0xffff)
    end, other = (0x55291, 0x55825) if index else (0x55825, 0x55291)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=other, end=other)
    cpu.emu_start(0x5554c, end, count=400)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert cpu.reg_read(UC_X86_REG_ESI) == wall - 32
    assert unpack("<i", cpu.mem_read(FRAME + 0x24, 4)) == (index - 1,)

    color = 2 + (clock & 2) * 4 if index == selected or (selection_mode > 0 and visible) else 2
    assert cpu.mem_read(FRAME + 0x4c, 1) == bytes([color])
    coordinates = [(dx, dy) for dy in (-2, 2) for dx in range(-2, 3)]
    coordinates += [(dx, dy) for dx in (-2, 2) for dy in range(-1, 2)]
    offsets = [(y + 200 + dy) * 640 + x + 320 + dx + page for dx, dy in coordinates]
    masks = [(0x80 >> (offset % 8)) << 8 | 8 for offset in offsets]
    assert ports == [(PORT, 2, color << 8)] + [(PORT, 2, mask) for mask in masks]
    assert reads == [(VGA + offset // 8, 1) for offset in offsets]
    assert writes == [(VGA + offset // 8, 1, 8) for offset in offsets]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        draw_marker(raw, *case)
    mutations = ((0x5554d, 3, CASES[1]), (0x555cb, 0xfd, CASES[0]), (0x555e5, 0xc4, CASES[0]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            draw_marker(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
