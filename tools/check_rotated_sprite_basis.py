"""Check rotated-sprite scaling, projected corners, and clip-call arguments."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI,
    UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

FRAME = STACK - 0xd0
SCALED, UNSCALED, CLIP, DRAW, REJECT = 0x574d1, 0x5754b, 0x59135, 0x577aa, 0x5912a
CORNERS_X, CORNERS_Y = DS + 0x1cd160, DS + 0x1d1160
VIEW_WIDTH, SCREEN_WIDTH, VIEW_RANGE, SCALE, RECIP = 272, 384, 69000, 74000, 46000
WIDTH, HEIGHT, ORIGIN_X, ORIGIN_Y, ZOOM = 30, 38, 9, 15, 0x11000
RECT = (10, 8, 300, 188)
STRAIGHT, ANGLED = (0, 16384), (8192, 14189)
CASES = (
    (8, 128, 96, STRAIGHT, RECT, 4),
    (0, 128, 96, ANGLED, RECT, 4),
    (2, 128, 96, ANGLED, RECT, 4),
    (10, 128, 96, ANGLED, RECT, 4),
    (8, 128, -70, STRAIGHT, RECT, 4),
    (8, 128, 260, ANGLED, RECT, 4),
    (8, -60, 96, ANGLED, RECT, 4),
    (8, 128, 96, ANGLED, RECT, 2),
)
MUTATIONS = ((0x5758d, 4, 0), (0x57540, 0x54, 2),
             (0x5777c, 0x49, 1), (0x57796, 15, 1))


def trunc_div(n, d):
    return (abs(n) // d) * (-1 if n < 0 else 1)


def check(memory, flags, x, y, sc, rect, clip_result):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    left, top, right, bottom = rect
    sine, cosine = sc
    frame = bytearray(0xf4)
    for at, i in ((0x40, sine), (0x44, cosine), (0x48, (left + right + 2) << 15),
                  (0x4c, WIDTH), (0x50, y << 16), (0x54, ORIGIN_X), (0x58, ZOOM),
                  (0xa8, HEIGHT), (0xe0, flags), (0xe4, left), (0xe8, top),
                  (0xec, right), (0xf0, bottom)):
        pack_into("<i", frame, at, i)
    cpu.mem_write(FRAME, bytes(frame))
    for off, val in ((0x140b5, VIEW_WIDTH), (0x287e90, SCREEN_WIDTH), (0x287e7c, VIEW_RANGE),
                     (0x286b00, SCALE), (0x286bac, RECIP)):
        cpu.mem_write(DS + off, pack("<i", val))
    sentinel = (-999, -998, -997, -996)
    cpu.mem_write(CORNERS_X, pack("<4i", *sentinel))
    cpu.mem_write(CORNERS_Y, pack("<4i", *sentinel))
    start = SCALED if flags & 2 else UNSCALED
    initial_x = (x << 16) - (0xa00000 if flags & 2 else 0)
    for reg, val in ((UC_X86_REG_ESP, FRAME), (UC_X86_REG_ESI, ORIGIN_Y),
                     (UC_X86_REG_EAX, flags & 8), (UC_X86_REG_EDI, initial_x)):
        cpu.reg_write(reg, val & 0xffffffff)

    calls = []

    def clip(emu, _address, _size, _data):
        regs = UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX
        calls.append(tuple(emu.reg_read(reg) for reg in regs))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack("<I", emu.mem_read(stack, 4))[0]
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EAX, clip_result)
        emu.reg_write(UC_X86_REG_EIP, ret)

    def stop(emu, _address, _size, _data):
        emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, clip, begin=CLIP, end=CLIP)
    for address in (DRAW, REJECT):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(start, 0, count=1000)

    x, y, zoom = x << 16, y << 16, ZOOM
    if flags & 2:
        width = SCREEN_WIDTH if flags & 8 else VIEW_WIDTH
        factor = VIEW_RANGE * SCREEN_WIDTH // 320 if flags & 8 else SCALE
        x = ((left + right + 2) << 15) + trunc_div((x - 0xa00000) * width, 320)
        y = ((top + bottom + 2) << 15) + ((y - 0x640000) * factor >> 16)
        zoom = zoom * factor >> 16
    zc, zs = zoom * cosine >> 14, zoom * sine >> 14
    xc, xs = (zc * RECIP >> 16, zs * RECIP >> 16) if flags & 2 or not flags & 8 else (zc, zs)
    a = y - (zs * ORIGIN_X + zc * ORIGIN_Y)
    y_corners = (a, a + zs * WIDTH, a + zs * WIDTH + zc * HEIGHT, a + zc * HEIGHT)
    a = x - (xc * ORIGIN_X - xs * ORIGIN_Y)
    x_corners = (a, a + xc * WIDTH, a + xc * WIDTH - xs * HEIGHT, a - xs * HEIGHT)
    y_rejected = max(y_corners) < top << 16 or min(y_corners) > bottom << 16
    x_rejected = max(x_corners) < left << 16 or min(x_corners) > right << 16
    assert unpack("<4i", cpu.mem_read(CORNERS_Y, 16)) == y_corners
    assert unpack("<4i", cpu.mem_read(CORNERS_X, 16)) == (sentinel if y_rejected else x_corners)
    expected_calls = [] if y_rejected or x_rejected else [
        (left << 16, top << 16, (right + 1) << 16, (bottom + 1) << 16)
    ]
    assert calls == expected_calls
    assert cpu.reg_read(UC_X86_REG_EIP) == (DRAW if calls and clip_result >= 3 else REJECT)
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for case in CASES:
        check(memory, *case)
    for address, replacement, witness in MUTATIONS:
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check(bytes(changed), *CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(MUTATIONS)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
