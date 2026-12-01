"""Check fixed-point 2D camera crosshair projection and all three line calls."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_draw_2d_map_wall_lines import ARGS, DRAWLINE
from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

TIMER, SINTABLE = 0x31ec4, 0x2300a0
CASES = ((781, 16384, 9638, -14436), (-323, 5481, -6219, 15173),
         (1031, 131072, 15993, -16091), (0, 128, 0, 0))


def divide_axis(value):
    return value // 768 if value >= 0 else -(-value // 768)


def check_crosshair(memory, angle, zoom, sine_x, sine_y):
    cpu = engine(memory)
    cpu.mem_write(FRAME, pack("<ih", zoom, angle))
    for phase, value in ((512, sine_x), (0, sine_y)):
        cpu.mem_write(DS + SINTABLE + ((angle + phase) & 2047) * 2, pack("<h", value))
    calls, ticks = [], []

    def renderer(emu, _address, _size, _user):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, color = unpack("<II", emu.mem_read(sp, 8))
        calls.append((ret, *(emu.reg_read(reg) for reg in ARGS), color))
        emu.reg_write(UC_X86_REG_ESP, sp + 8)
        emu.reg_write(UC_X86_REG_EIP, ret)

    def timer(emu, _address, _size, _user):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(sp, 4))
        ticks.append(ret)
        emu.reg_write(UC_X86_REG_ESP, sp + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, renderer, begin=DRAWLINE, end=DRAWLINE)
    cpu.hook_add(UC_HOOK_CODE, timer, begin=TIMER, end=TIMER)
    cpu.emu_start(0x55d5b, 0x55e24, count=160)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x55e24
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert ticks == [0x55d65]
    p, q = sine_x * zoom >> 11, sine_y * zoom >> 11
    x, y = divide_axis(p), divide_axis(q)
    expected = [
        (0x55dec, 320 + x, 200 + y, 320 - x, 200 - y, 15),
        (0x55e08, 320 + x, 200 + y, 320 + y, 200 - x, 15),
        (0x55e24, 320 + x, 200 + y, 320 - y, 200 + x, 15),
    ]
    assert calls == [tuple(v & 0xffffffff for v in row) for row in expected]


def check_sprite_arrow(memory, angle, thick, sine_x, sine_y):
    cpu = engine(memory)
    x, y, zoom, color, sprite = 23, -44, 31321, 7, 9
    sprite_offset = sprite * 44
    cpu.mem_write(FRAME, pack("<I", zoom))
    for offset, value in ((0x28, x), (0x2c, y), (0x38, y), (0x3c, x),
                          (0x40, color), (0x44, y + 200), (0x48, x + 320), (0x4c, color)):
        cpu.mem_write(FRAME + offset, pack("<i", value))
    cpu.mem_write(DS + 0x2040bc + sprite_offset, pack("<h", angle))
    cpu.mem_write(DS + 0x2040ac + sprite_offset, pack("<H", 256 if thick else 0))
    for phase, value in ((512, sine_x), (0, sine_y)):
        cpu.mem_write(DS + SINTABLE + ((angle + phase) & 2047) * 2, pack("<h", value))
    cpu.reg_write(UC_X86_REG_ESI, sprite_offset)
    calls = []

    def renderer(emu, _address, _size, _user):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, line_color = unpack("<II", emu.mem_read(sp, 8))
        calls.append((ret, *(emu.reg_read(reg) for reg in ARGS), line_color))
        emu.reg_write(UC_X86_REG_ESP, sp + 8)
        emu.reg_write(UC_X86_REG_EIP, ret)

    cpu.hook_add(UC_HOOK_CODE, renderer, begin=DRAWLINE, end=DRAWLINE)
    cpu.emu_start(0x55bf5, 0x55d34, count=250)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x55d34
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    dx, dy = (divide_axis(v * zoom >> 11) for v in (sine_x, sine_y))
    sx, sy, ex, ey = x + 320, y + 200, x + 320 + dx, y + 200 + dy
    expected = []
    if thick:
        if (angle + 256) & 512:
            offsets = ((0x55ce8, -1, 0), (0x55d04, 1, 0))
        else:
            offsets = ((0x55cb2, 0, -1), (0x55d04, 0, 1))
        expected = [(site, sx + ox, sy + oy, ex + ox, ey + oy, color) for site, ox, oy in offsets]
        color += 8
    expected.append((0x55d34, sx, sy, ex, ey, color))
    assert calls == [tuple(v & 0xffffffff for v in row) for row in expected]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        check_crosshair(raw, *case)
    arrows = ((140, 0, 1638, -9001), (140, 1, 3100, 10011), (380, 1, -3251, 9123))
    for case in arrows:
        check_sprite_arrow(raw, *case)
    mutations = ((0x55dc0, 0xc7, check_crosshair, CASES[0]),
                 (0x55d8b, 0, check_crosshair, CASES[1]),
                 (0x55d99, 0xfe, check_crosshair, CASES[0]),
                 (0x55c9f, 0xfe, check_sprite_arrow, arrows[1]),
                 (0x55c92, 1, check_sprite_arrow, arrows[2]))
    for address, replacement, check, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES) + len(arrows), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
