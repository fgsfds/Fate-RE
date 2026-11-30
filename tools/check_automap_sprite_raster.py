"""Check automap floor-sprite span selection and final raster inputs."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_automap_entry import FRAME
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

MASKED, TRANSLUCENT, FILL = 0x74a50, 0x74bc0, 0x5bfb7
ORIGIN_X, ORIGIN_Y = 0x286ad0, 0x286ad4
X1, X2, Y1, Y2 = 0x286a80, 0x286a4c, 0x286a50, 0x286a58
CASES = (0x20, 0x22, 0x24, 0x26)
MUTATIONS = ((0x5b157, 4, 1), (0x5b1a0, 0xd9, 2), (0x5b1d9, 21, 3))


def check(memory, flags):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    sprite = DS + 0x2040a0 + 22 * 44
    x1, x2, y1, y2, origin_x, origin_y = -73109, 47, 90812, -133, -1559, 251
    for off, value in ((X1, x1), (X2, x2), (Y1, y1), (Y2, y2), (ORIGIN_X, origin_x)):
        cpu.mem_write(DS + off, pack("<i", value))
    width, height, count = 7, 3, 11
    cpu.mem_write(FRAME + 0x7c, pack("<I", sprite))
    cpu.mem_write(FRAME + 0x84, pack("<I", count))
    cpu.mem_write(FRAME + 0x94, pack("<I", height))
    cpu.mem_write(sprite + 0x0c, pack("<h", flags))
    cpu.reg_write(UC_X86_REG_EAX, origin_y)
    cpu.reg_write(UC_X86_REG_EBP, width)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    calls = []

    def service(emu, address, *_):
        args = (emu.reg_read(UC_X86_REG_EAX),)
        if address != FILL:
            args += (emu.reg_read(UC_X86_REG_EBX),)
        calls.append((address, args))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(stack, 4))
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (MASKED, TRANSLUCENT, FILL):
        cpu.hook_add(UC_HOOK_CODE, service, begin=address, end=address)
    cpu.emu_start(0x5b147, 0x5b216, count=400)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5b216
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert calls == [(TRANSLUCENT if flags & 2 else MASKED, (width, height)), (FILL, (count,))]
    if flags & 4:
        x1, y1, origin_x = -x1, -y1, -origin_x
    for off, value in ((X1, x1 << 2), (X2, x2), (Y1, y1), (Y2, y2 << 2),
                       (ORIGIN_X, origin_x << 22), (ORIGIN_Y, origin_y << 22),
                       (0x286aa4, y1 << 2), (0x286aa8, x2 << 2)):
        assert unpack("<I", cpu.mem_read(DS + off, 4)) == (value & 0xffffffff,), hex(off)


AXIS_CASES = (
    ((37, 29, -13, 71), 0x20),
    ((-31, 13, -87, -25), 0x22),
    ((0, 0, -57, 31), 0x22),
    ((33, -17, 0, 0), 0x26),
)
CENTER_CASES = ((3432963, 8315731, 320, 200), (-412043, 935301, 640, 480))


def check_axes(memory, offsets, flags):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    dx_u, dy_u, dx_v, dy_v = offsets
    x, y, cosine, sine = 3871, -2163, 12893, -3449
    sprite = DS + 0x2040a0 + 31 * 44
    for off, value in ((0x14, x), (0x20, x + dx_v), (0x24, y - dy_v),
                       (0x30, x + dx_u), (0x34, y + dy_u), (0x40, y),
                       (0x48, sine), (0x4c, cosine), (0x7c, sprite)):
        cpu.mem_write(FRAME + off, pack("<i", value))
    for off in (X1, X2, Y1, Y2):
        cpu.mem_write(DS + off, pack("<i", -123))
    cpu.mem_write(sprite + 0x0c, pack("<h", flags))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    stop, alternate = (0x5b07a, 0x5b216) if (dx_u or dy_u) and (dx_v or dy_v) else (0x5b216, 0x5b07a)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                 begin=alternate, end=alternate)
    cpu.emu_start(0x5aeff, stop, count=400)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert cpu.mem_read(DS + 0x2891d7, 1) == bytes([1 + ((flags & 2) >> 1)])

    def axis(a, b):
        inverse = 0x40000000 // (a * a + b * b)
        return ((a * cosine + b * sine) >> 10) * inverse >> 10, ((a * sine - b * cosine) >> 10) * inverse >> 10

    u = axis(dx_u, dy_u) if (dx_u or dy_u) else (-123, -123)
    v = axis(dy_v, dx_v) if stop == 0x5b07a else (-123, -123)
    for off, value in ((X1, u[0]), (Y1, u[1]), (X2, v[0]), (Y2, -123)):
        assert unpack("<i", cpu.mem_read(DS + off, 4)) == (value,), hex(off)
    if stop == 0x5b07a:
        assert cpu.reg_read(UC_X86_REG_EAX) == v[1] & 0xffffffff


def check_center(memory, reference_x, reference_y, width, height):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    a, b, c, d = 13101229, -238594, 7718329, 11685937
    for off, value in ((X1, a), (Y1, b), (X2, c), (Y2, d),
                       (0x287e90, width), (0x287e8c, height)):
        cpu.mem_write(DS + off, pack("<i", value))
    cpu.mem_write(FRAME + 0x44, pack("<i", reference_x))
    cpu.mem_write(FRAME + 0x3c, pack("<i", reference_y))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.emu_start(0x5b0cf, 0x5b147, count=200)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5b147
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    x = (reference_x >> 8) - (width << 7)
    y = (reference_y >> 8) - (height << 7)
    assert unpack("<i", cpu.mem_read(FRAME + 0x44, 4)) == (x,)
    assert unpack("<i", cpu.mem_read(FRAME + 0x3c, 4)) == (y,)
    assert unpack("<i", cpu.mem_read(DS + ORIGIN_X, 4)) == ((-y * a - x * b) >> 28,)
    assert cpu.reg_read(UC_X86_REG_EAX) == ((x * c - y * d) >> 28) & 0xffffffff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for flags in CASES:
        check(raw, flags)
    for address, replacement, witness in MUTATIONS:
        memory = bytearray(raw)
        assert memory[address] != replacement
        memory[address] = replacement
        try:
            check(bytes(memory), CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    for case in AXIS_CASES:
        check_axes(raw, *case)
    for case in CENTER_CASES:
        check_center(raw, *case)
    for address, replacement, witness in ((0x5af16, 0x48, 1), (0x5af37, 0x29, 0)):
        memory = bytearray(raw)
        assert memory[address] != replacement
        memory[address] = replacement
        try:
            check_axes(bytes(memory), *AXIS_CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted axis mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES)+len(AXIS_CASES)+len(CENTER_CASES),
                             mutations=len(MUTATIONS)+2))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
