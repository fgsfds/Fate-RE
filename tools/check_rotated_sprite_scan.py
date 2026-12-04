"""Check rotated-sprite edge rasterization, tile use, and palette setup."""

import argparse
import json
from pathlib import Path
from struct import pack, pack_into, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX, UC_X86_REG_EIP,
    UC_X86_REG_ESP,
)

ENTRY, CACHE_LOAD, EXIT, REJECT = 0x5779f, 0x4bb0d, 0x579b3, 0x5912a
FRAME = STACK - 0xd0
RX, RY, UPPER, LOWER = (DS + n for n in (0x1cd160, 0x1d1160, 0x1a3e60, 0x19f360))
PIXELS, LOCKS, USED, BITS, PALETTES, SHADES = (
    DS + n for n in (0x1ffca0, 0x1f8ca0, 0x1ecda0, 0x14029, 0x203ca0, 0x289156)
)
TILE, PALETTE, ZOOM = 61, 7, 0x11000
TILE_ADDRESS, PALETTE_ADDRESS = 0x360000, 0x385000
FIX, PAD = 0x10000, 0x7f
RECTANGLE = ((2 * FIX, 4 * FIX), (7 * FIX, 4 * FIX),
             (7 * FIX, 11 * FIX), (2 * FIX, 11 * FIX))
SLOPED = ((3 * FIX + 256, 4 * FIX), (8 * FIX + 199, 7 * FIX),
          (11 * FIX, 16 * FIX), (5 * FIX, 18 * FIX))
TRIANGLE = (SLOPED[0], SLOPED[1], SLOPED[3])
CASES = (
    (RECTANGLE, True, 198, 3, 16),
    (SLOPED, False, 0, 25, 16),
    (TRIANGLE, True, 201, -3, 16),
    (SLOPED, True, 200, 3, 0),
    (RECTANGLE[:2], False, 2, 4, 8),
)
MUTATIONS = ((0x578ac, 0x41, 1), (0x57912, 197, 0), (0x5791b, 67, 0),
             (0x5799a, 7, 0))


def trunc_div(n, d):
    return (abs(n) // abs(d)) * (-1 if (n < 0) != (d < 0) else 1)


def edge_rows(vertices):
    upper = [PAD] * 16
    lower = [PAD] * 16
    for (x0, y0), (x1, y1) in zip((vertices[-1], *vertices[:-1]), vertices):
        if (x0 >> 16) == (x1 >> 16):
            continue
        slope = trunc_div((y1 - y0) << 16, x1 - x0)
        if x1 > x0:
            row = upper
        else:
            row = lower
            x0, x1, y0 = x1, x0, y1
        y = y0 + ((slope * (((x0 >> 16) << 16) + 65535 - x0)) >> 16)
        for x in range(x0 >> 16, x1 >> 16):
            row[x] = y >> 16
            y += slope
    return tuple(upper), tuple(lower)


def check(memory, vertices, cached, lock, shade, shade_count):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    frame = bytearray(0xf4)
    for at, value in ((0x58, ZOOM), (0xd4, TILE), (0xd8, shade & 255), (0xdc, PALETTE)):
        pack_into("<I", frame, at, value)
    cpu.mem_write(FRAME, bytes(frame))
    cpu.mem_write(RX, pack("<" + "i" * len(vertices), *(v[0] for v in vertices)))
    cpu.mem_write(RY, pack("<" + "i" * len(vertices), *(v[1] for v in vertices)))
    for address in (UPPER, LOWER):
        cpu.mem_write(address, pack("<16h", *([PAD] * 16)))
    cpu.mem_write(PIXELS + 4 * TILE, pack("<I", TILE_ADDRESS if cached else 0))
    cpu.mem_write(LOCKS + TILE, bytes((lock,)))
    cpu.mem_write(USED + (TILE >> 3), bytes((73,)))
    cpu.mem_write(BITS, bytes(1 << i for i in range(8)))
    cpu.mem_write(PALETTES + 4 * PALETTE, pack("<I", PALETTE_ADDRESS))
    cpu.mem_write(SHADES, pack("<h", shade_count))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EAX, len(vertices))
    calls = []

    def load(emu, _address, _size, _data):
        calls.append(emu.reg_read(UC_X86_REG_EAX))
        emu.mem_write(PIXELS + 4 * TILE, pack("<I", TILE_ADDRESS))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret = unpack("<I", emu.mem_read(stack, 4))[0]
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    def stop(emu, _address, _size, _data):
        emu.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, load, begin=CACHE_LOAD, end=CACHE_LOAD)
    for address in (EXIT, REJECT):
        cpu.hook_add(UC_HOOK_CODE, stop, begin=address, end=address)
    cpu.emu_start(ENTRY, 0, count=1000)
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    if len(vertices) < 3:
        assert cpu.reg_read(UC_X86_REG_EIP) == REJECT and calls == []
        return

    expected = edge_rows(vertices)
    for address, row in zip((UPPER, LOWER), expected):
        assert unpack("<16h", cpu.mem_read(address, 32)) == row
    assert unpack("<2i", cpu.mem_read(FRAME + 0x64, 8)) == (
        max(v[0] for v in vertices), min(v[0] for v in vertices))
    assert cpu.reg_read(UC_X86_REG_EIP) == EXIT and calls == ([] if cached else [TILE])
    assert cpu.mem_read(LOCKS + TILE, 1) == bytes((199 if lock < 200 else lock,))
    assert cpu.mem_read(USED + (TILE >> 3), 1) == bytes((73 | (1 << (TILE & 7)),))
    assert unpack("<I", cpu.mem_read(FRAME + 0xa4, 4)) == (TILE_ADDRESS,)
    clamped = max(0, min(shade, shade_count - 1))
    assert cpu.mem_read(FRAME + 0xd8, 1) == bytes((clamped,))
    assert unpack("<I", cpu.mem_read(FRAME + 0x5c, 4)) == (PALETTE_ADDRESS + (clamped << 8),)
    assert (cpu.reg_read(UC_X86_REG_EAX), cpu.reg_read(UC_X86_REG_EDX), cpu.reg_read(UC_X86_REG_EBX)) == (0, 1, ZOOM)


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
