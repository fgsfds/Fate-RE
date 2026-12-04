"""Check 2D-map sprite marker visibility, colors and projected bounds."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_draw_2d_map_visibility import EDITOR
from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE, UC_HOOK_INSN
from unicorn.x86_const import UC_X86_INS_OUT, UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

SPRITES, SHOW_SPRITES = 0x2040a0, 0x1ecfa0
CASES = (
    (0, 4, 0, 0, 0, 0, -1, 3, 4),
    (0, 5, 1, 0, 0, 0, -1, 7, 5),
    (1, 7, 0, 1, 2, 0, 7 + 16384, -318, 7),
    (1, 9, 1, 1, 2, 1, -1, 7, 5),
    (1, 10, 0, 1, 2, 1, -1, 318, 5),
    (1, 11, 0, 0, 2, 0, -1, 30, -199),
    (1, 12, 0, 0, 2, 0, -1, 30, 140),
)


def sprite_case(memory, editor, index, visible, blocking, clock, selection, selected, x, y):
    cpu = engine(memory)
    zoom, center_x, center_y, height = 16384, 932, -1922, 320
    cpu.mem_write(FRAME, pack("<iiii", zoom, 0, center_y, center_x))
    cpu.mem_write(FRAME + 0x4c, b"\xff")
    address = DS + SPRITES + index * 44
    cpu.mem_write(address, pack("<iiiH", x + center_x, y + center_y, 0, blocking))
    cpu.mem_write(DS + EDITOR, pack("<h", editor))
    cpu.mem_write(DS + 0x289142, pack("<h", selected))
    cpu.mem_write(DS + 0x28913a, pack("<h", selection))
    cpu.mem_write(DS + 0x287e74, bytes([clock]))
    cpu.mem_write(DS + 0x14029, bytes([1 << b for b in range(8)]))
    bits = bytearray(2)
    bits[index // 8] = visible << (index % 8)
    cpu.mem_write(DS + SHOW_SPRITES, bytes(bits))
    cpu.mem_write(DS + 0x286a5c, pack("<i", height))
    cpu.reg_write(UC_X86_REG_EBP, index)
    page = 35
    cpu.mem_write(DS + 0x286a74, pack("<I", page))
    ports = []

    def out(_emu, port, size, value, _user):
        ports.append((port, size, value))

    cpu.hook_add(UC_HOOK_INSN, out, None, 1, 0, UC_X86_INS_OUT)
    skip = editor != 1 and not visible
    draw = not skip and 2 <= x + 320 <= 637 and 2 <= y + 200 <= height - 3
    end, other = (0x55bf5, 0x55d34) if draw else (0x55d34, 0x55bf5)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=other, end=other)
    cpu.emu_start(0x5585b, end, count=450)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    if skip:
        expected = 255
    else:
        assert cpu.reg_read(UC_X86_REG_ESI) == index * 44
        assert unpack("<ii", cpu.mem_read(FRAME + 0x28, 8)) == (x, y)
        expected = 5 if blocking else 3
        if editor == 1 and (selected == index + 16384 or selection > 0 and visible):
            expected += 4 * (clock & 2)
    assert cpu.mem_read(FRAME + 0x4c, 1) == bytes([expected])
    if draw:
        coordinates = [(dx, dy) for dy in (-2, 2) for dx in range(-1, 2)]
        coordinates += [(dx, dy) for dx in (-2, 2) for dy in range(-1, 2)]
        coordinates += [(1, 1), (-1, 1), (1, -1), (-1, -1)]
        offsets = [(y + 200 + dy) * 640 + x + 320 + dx + page for dx, dy in coordinates]
        masks = [(0x80 >> (offset % 8)) << 8 | 8 for offset in offsets]
        assert ports == [(0x3ce, 2, expected << 8)] + [(0x3ce, 2, mask) for mask in masks]
    else:
        assert not ports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        sprite_case(raw, *case)
    mutations = ((0x5589b, 4, CASES[1]), (0x558d0, 1, CASES[2]), (0x55955, 3, CASES[2]),
                 (0x55b67, 0x80, CASES[2]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            sprite_case(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
