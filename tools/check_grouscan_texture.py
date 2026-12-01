"""Check slope texture orientation, camera depth scaling, and plane panning."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP

CASES = ((0, 0, 0x75), (4 | 8, 1, 0x66), (16, 0, 0x57), (4 | 16 | 32 | 8, 1, 0x84))

def store(cpu, address, value):
    cpu.mem_write(address, pack("<I", value & 0xffffffff))

def load(cpu, address):
    return unpack("<i", cpu.mem_read(address, 4))[0]

def signed(value):
    value &= 0xffffffff
    return value if value < 0x80000000 else value - 0x100000000

def texture_case(memory, flags, floor, tile_size):
    cpu = engine(memory)
    view = (17917, -93221, 75192, -98155, -620775, 711855)
    names = (0x286a80, 0x286a50, 0x286a4c, 0x286a58, 0x286a78, 0x286a7c)
    wx, wy, px, py, pz = 12974, 9277, 11831, 6217, 297
    plane, dx, dy, tile = 2058, -3418, 7918, 67
    wall, sector = DS + 0x2310a0 + 32 * 25, DS + 0x27c3a0 + 40 * 18
    ceiling_pan = (143, 27)
    floor_pan = (92, 158)
    for off, value in zip(names, view, strict=True):
        store(cpu, DS + off, value)
    for address, value in ((DS + 0x286ad0, px), (DS + 0x286ad4, py), (DS + 0x286ad8, pz),
                           (FRAME + 0x28, plane), (FRAME + 0x2c, dx), (FRAME + 0x24, dy),
                           (FRAME + 0x30, wall), (wall, wx), (wall + 4, wy)):
        store(cpu, address, value)
    cpu.mem_write(DS + 0x286a84, bytes([flags]))
    cpu.mem_write(DS + 0x289144, pack("<h", tile))
    cpu.mem_write(DS + 0x1e5fe0 + tile, bytes([tile_size]))
    cpu.mem_write(FRAME + 0x64, bytes([floor]))
    cpu.mem_write(sector + 22, bytes(ceiling_pan))
    cpu.mem_write(sector + 30, bytes(floor_pan))
    cpu.reg_write(UC_X86_REG_EBP, sector)
    cpu.emu_start(0x5f74f, 0x5f9d7, count=210)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5f9d7
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME

    x, y, vx, vy, ax, ay = view
    if flags & 4:
        x, y, vx, vy, ax, ay = y, x, -vy, -vx, -ay, -ax
    if flags & 16:
        x, vx, ax = -x, -vx, -ax
    if flags & 32:
        y, vy, ay = -y, -vy, -ay
    distance = ((plane - pz) << 8) + ((dx * (py - wy) - dy * (px - wx)) >> 9)
    vx, vy = vx * distance >> 20, vy * -distance >> 20
    ax, ay = ax * distance >> 28, ay * -distance >> 28
    scale = int(bool(flags & 8))
    sx, sy = 8 - (tile_size & 15) + scale, 8 - (tile_size >> 4) + scale
    xpan, ypan = floor_pan if floor else ceiling_pan
    expected = ((x << (sx + 12)) + (xpan << 24), (y << (sy + 12)) + (ypan << 24),
                vx << sx, vy << sy, ax << sx, ay << sy)
    assert tuple(load(cpu, DS + off) for off in names) == tuple(map(signed, expected))
    assert (load(cpu, FRAME + 0x28), load(cpu, FRAME + 0x34), load(cpu, FRAME + 0x54)) == (distance, sx, sy)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        texture_case(raw, *case)
    mutations = ((0x5f756, 0x75, CASES[1]), (0x5f907, 16, CASES[1]),
                 (0x5f995, 23, CASES[0]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            texture_case(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
