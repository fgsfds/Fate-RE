"""Check 2D wall projection, thick-line offsets, and the editor marker gate."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_draw_2d_map_visibility import EDITOR, WALLS
from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

DRAWLINE = 0x548ce
ARGS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)
CASES = (
    (16384, (-15, 5), (14, 9), 0, 1),
    (16384, (-16, 5), (24, 14), 64, 1),
    (8192, (4, -70), (17, 70), 64, 1),
    (127, (0, 0), (300, 42), 64, 1),
    (16384, (317, 8), (319, 10), 0, 1),
    (16384, (900000, -800000), (17, 9), 0, 0),
)


def line_case(memory, zoom, first, second, cstat, editor):
    cpu = engine(memory)
    walls = DS + WALLS
    center_x, center_y, ydim, color = -4727, 4192, 400, 5
    cpu.mem_write(walls, pack("<iihhhH", first[0] + center_x, first[1] + center_y, 1, -1, -1, cstat))
    cpu.mem_write(walls + 32, pack("<ii", second[0] + center_x, second[1] + center_y))
    cpu.mem_write(FRAME, pack("<iiii", zoom, 0, center_y, center_x))
    cpu.mem_write(FRAME + 0x4c, bytes([color]))
    cpu.mem_write(DS + EDITOR, pack("<h", editor))
    cpu.mem_write(DS + 0x286a5c, pack("<i", ydim))
    cpu.reg_write(UC_X86_REG_ESI, walls)
    calls = []

    def renderer(emu, _address, _size, _user):
        sp = emu.reg_read(UC_X86_REG_ESP)
        return_site, line_color = unpack("<II", emu.mem_read(sp, 8))
        calls.append((return_site, *(emu.reg_read(reg) for reg in ARGS), line_color))
        emu.reg_write(UC_X86_REG_ESP, sp + 8)
        emu.reg_write(UC_X86_REG_EIP, return_site)

    cpu.hook_add(UC_HOOK_CODE, renderer, begin=DRAWLINE, end=DRAWLINE)
    x1, y1 = tuple(value * zoom >> 14 for value in first)
    x2, y2 = tuple(value * zoom >> 14 for value in second)
    end, other = 0x5554c, 0x5580d
    if zoom < 256 or editor != 1 or not (2 <= x1 + 320 <= 637 and 2 <= y1 + 200 <= ydim - 3):
        end, other = other, end
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=other, end=other)
    cpu.emu_start(0x55382, end, count=200)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME

    expected = []
    if cstat & 64:
        horizontal = abs(x2 - x1) >= abs(y2 - y1)
        offsets = ((0x55457, 0, 1), (0x554c3, 0, -1)) if horizontal else (
            (0x554a2, 1, 0), (0x554c3, -1, 0))
        for ret, dx, dy in offsets:
            expected.append((ret, x1 + 320 + dx, y1 + 200 + dy, x2 + 320 + dx, y2 + 200 + dy, color))
        color += 8
    expected.append((0x55500, x1 + 320, y1 + 200, x2 + 320, y2 + 200, color))
    assert calls == [tuple(value & 0xffffffff for value in call) for call in expected]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        line_case(raw, *case)
    mutations = ((0x55433, 0xc8, CASES[1]), (0x554c7, 9, CASES[2]), (0x55528, 0x7c, CASES[4]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            line_case(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
