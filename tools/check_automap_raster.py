"""Check automap texture dimensions, orientation, panning and fill arguments."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_automap_entry import FRAME
from check_start_hook import DS, image
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

BEGIN, END, SET_SIZE, FILL = 0x5a516, 0x5a733, 0x73ff0, 0x5bfb7
X1, X2, Y1, Y2 = 0x286a80, 0x286a4c, 0x286a50, 0x286a58
ORIGIN_X, ORIGIN_Y, STEP_X, STEP_Y = 0x286ad0, 0x286ad4, 0x286aa4, 0x286aa8
XS, YS = 0x2891d5, 0x2891d6
CASES = ((0, 0x53, 55, 29), (8, 0x72, 199, 17), (4, 0x34, 0, 2),
         (16, 0x35, 127, 253), (32, 0x24, 211, 18), (60, 0x9a, 241, 11))
MUTATIONS = ((0x5a52c, 9, 0), (0x5a633, 32, 3), (0x5a6f3, 21, 1))


def check(memory, orientation, size, pan_x, pan_y):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    sector, tile, texture, nverts = DS + 0x27c3a0, 317, 0x350000, 7
    x1, x2, y1, y2, origin_x, origin_y = -3312, 6731, -24769, 10339, 41647, -97011
    for off, value in ((X1, x1), (X2, x2), (Y1, y1), (Y2, 0),
                       (ORIGIN_X, origin_x), (ORIGIN_Y, origin_y), (0x286a84, orientation),
                       (0x286a90, texture)):
        cpu.mem_write(DS + off, pack("<i", value))
    cpu.mem_write(DS + 0x289144, pack("<h", tile))
    cpu.mem_write(DS + 0x1e5fe0 + tile, bytes([size]))
    cpu.mem_write(sector + 0x1e, bytes([pan_x, pan_y]))
    cpu.mem_write(FRAME + 0x74, pack("<I", sector))
    cpu.mem_write(FRAME + 0x84, pack("<I", nverts))
    cpu.reg_write(UC_X86_REG_EAX, y2)
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    calls = []

    def raster(emu, address, *_):
        regs = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX) if address == SET_SIZE else (UC_X86_REG_EAX,)
        calls.append((address, tuple(emu.reg_read(reg) for reg in regs)))
        stack = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(stack, 4))
        emu.reg_write(UC_X86_REG_ESP, stack + 4)
        emu.reg_write(UC_X86_REG_EIP, ret)

    for address in (SET_SIZE, FILL):
        cpu.hook_add(UC_HOOK_CODE, raster, begin=address, end=address)
    cpu.emu_start(BEGIN, END, count=1000)
    assert cpu.reg_read(UC_X86_REG_EIP) == END
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    x_exp, y_exp = size & 15, size >> 4
    assert calls == [(SET_SIZE, (x_exp, y_exp, texture)), (FILL, (nverts,))], calls
    sx, sy = 8 - x_exp + bool(orientation & 8), 8 - y_exp + bool(orientation & 8)
    assert cpu.mem_read(DS + XS, 2) == bytes([sx & 255, sy & 255])
    if orientation & 4:
        x1, y2 = -y2, -x1
        x2, y1 = y1, x2
        origin_x, origin_y = -origin_y, -origin_x
    if orientation & 16:
        x1, y1, origin_x = -x1, -y1, -origin_x
    if orientation & 32:
        x2, y2, origin_y = -x2, -y2, -origin_y
    for off, wanted in (
        (X1, x1 << (sx & 31)), (X2, x2), (Y1, y1), (Y2, y2 << (sy & 31)),
        (STEP_X, y1 << (sx & 31)), (STEP_Y, x2 << (sy & 31)),
        (ORIGIN_X, (origin_x << ((sx + 20) & 31)) + (pan_x << 24)),
        (ORIGIN_Y, (origin_y << ((sy + 20) & 31)) - (pan_y << 24)),
    ):
        actual = unpack("<I", cpu.mem_read(DS + off, 4))[0]
        assert actual == wanted & 0xffffffff, (hex(off), hex(actual), hex(wanted & 0xffffffff))


LENGTH_CASES = ((0, 0), (35, 0), (35, 1500), (1024, 57000), (1048576, 30000))
LENGTH_BEGIN = (0x5a320, 0x5a4a7)


def check_wall_length(memory, begin, length_squared, table_value):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    float_bytes = pack("<f", length_squared)
    exponent = max(0, float_bytes[3] - 0x44)
    table_index = length_squared >> (2 * exponent)
    cpu.mem_write(DS + 0x1dfa60 + 2 * table_index, pack("<H", table_value))
    cpu.reg_write(UC_X86_REG_ESP, FRAME)
    cpu.reg_write(UC_X86_REG_EAX, length_squared)
    cpu.reg_write(UC_X86_REG_EBX, 0x59ab8200)
    result = ((table_value << exponent) & 0xffffffff) >> 10
    stop = begin + 66
    if begin == LENGTH_BEGIN[0]:
        stop, alternate = (0x5a36a, 0x5a733) if result else (0x5a733, 0x5a36a)
        cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(),
                     begin=alternate, end=alternate)
    cpu.emu_start(begin, stop, count=200)
    assert cpu.reg_read(UC_X86_REG_EIP) == stop
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert cpu.mem_read(DS + 0x286b20, 4) == float_bytes
    assert cpu.reg_read(UC_X86_REG_EBX) == result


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
    for begin in LENGTH_BEGIN:
        for case in LENGTH_CASES:
            check_wall_length(memory, begin, *case)
    for address, replacement, witness in ((0x5a361, 11, -1), (0x5a363, 0xc0, 1)):
        changed = bytearray(memory)
        assert changed[address] != replacement
        changed[address] = replacement
        try:
            check_wall_length(bytes(changed), LENGTH_BEGIN[0], *LENGTH_CASES[witness])
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted wall-length mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES) + len(LENGTH_CASES) * len(LENGTH_BEGIN),
                             mutations=len(MUTATIONS) + 2))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
