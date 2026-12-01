"""Check slope depth setup and the fixed-point wall-aligned texture rotation."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP

def store(cpu, address, value):
    cpu.mem_write(address, pack("<I", value & 0xffffffff))

def load(cpu, address):
    return unpack("<i", cpu.mem_read(address, 4))[0]

def depth_case(memory, aligned, column, sector_dx, sector_dy):
    cpu = engine(memory)
    x, y, half, reciprocal = -15631, 2369, 160, 119993
    sine, cosine, scale, horizon = -11963, 10731, 73110, 66
    sx, sy = -18631, 56771
    for offset, value in ((0x286ad0, x), (0x286ad4, y), (0x286b08, half), (0x286b04, reciprocal),
                          (0x286af8, sine), (0x286ac8, cosine), (0x286b14, scale), (0x286ae4, horizon),
                          (0x286a78, sx), (0x286a7c, sy), (0x286a84, 64 if aligned else 0)):
        store(cpu, DS + offset, value)
    for offset, value in ((4, column), (0x24, sector_dy), (0x2c, sector_dx)):
        store(cpu, FRAME + offset, value)
    end, other = (0x5f581, 0x5f74f) if aligned else (0x5f74f, 0x5f581)
    cpu.hook_add(UC_HOOK_CODE, lambda emu, *_: emu.emu_stop(), begin=other, end=other)
    cpu.emu_start(0x5f468, end, count=170)
    assert cpu.reg_read(UC_X86_REG_EIP) == end
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    factor = (column - half) * reciprocal
    x2 = (cosine << 4) - (sine * factor >> 27)
    y2 = (sine << 4) + (cosine * factor >> 27)
    zd = scale << 9
    row = (1 - horizon) * zd >> 10
    depth = row - ((sector_dx * y2 - sector_dy * x2) >> 17)
    step = -((sector_dx * sy - sector_dy * sx) >> 25)
    for address, value in (
        (0x286a80, x << 8), (0x286a50, -y << 8), (0x286a4c, x2), (0x286a58, y2),
        (0x286a8c, zd), (0x286a60, depth), (0x286a70, step),
    ):
        assert load(cpu, DS + address) == value
    assert load(cpu, FRAME + 0x34) == factor

def rotation_case(memory, rotation_x, rotation_y, factor):
    cpu = engine(memory)
    wall, wx, wy, px, py = DS + 0x2310a0 + 32 * 7, -4411, 5952, -3981, 3821
    vx, vy = 185993, -899911
    for address, value in ((wall, wx), (wall + 4, wy), (DS + 0x286ad0, px), (DS + 0x286ad4, py),
                           (DS + 0x286a4c, vx), (DS + 0x286a58, vy),
                           (FRAME + 0x30, wall), (FRAME + 0xc, rotation_x)):
        store(cpu, address, value)
    cpu.reg_write(UC_X86_REG_EDI, rotation_y & 0xffffffff)
    cpu.reg_write(UC_X86_REG_ECX, factor)
    cpu.emu_start(0x5f678, 0x5f74f, count=145)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5f74f
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    x, y = (wx - px) << 8, (wy - py) << 8
    expected = (
        (-x * rotation_x - y * rotation_y) >> 16,
        (((x * rotation_y - y * rotation_x) >> 16) * factor) >> 12,
        (vx * rotation_x + vy * rotation_y) >> 16,
        (((vx * rotation_y - vy * rotation_x) >> 16) * factor) >> 12,
    )
    assert tuple(load(cpu, DS + d) for d in (0x286a80, 0x286a50, 0x286a4c, 0x286a58)) == expected

def normalization_case(memory, tilt, rotation_y, table_value):
    cpu = engine(memory)
    store(cpu, FRAME + 0x1c, tilt)
    cpu.reg_write(UC_X86_REG_EAX, rotation_y & 0xffffffff)
    integer = tilt * tilt + 0x1000000
    bits, = unpack("<I", pack("<f", integer))
    exponent = (bits >> 24) - 0x44
    index = integer >> (2 * exponent)
    cpu.mem_write(DS + 0x1dfa60 + index * 2, pack("<H", table_value))
    cpu.emu_start(0x5f5c6, 0x5f619, count=80)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5f619
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert load(cpu, DS + 0x286b20) == bits
    assert cpu.reg_read(UC_X86_REG_EBX) == table_value << exponent
    assert load(cpu, FRAME + 0x20) == rotation_y


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    depths = ((False, 97, 37811, -23671), (True, 235, -73505, 11321))
    rotations = ((58199, -30254, 4188), (-20023, 60916, 5561))
    for case in depths:
        depth_case(raw, *case)
    for case in rotations:
        rotation_case(raw, *case)
    norms = ((0, 8794, 1891), (-9307, -2611, 61444))
    for case in norms:
        normalization_case(raw, *case)
    mutations = ((0x5f46f, 7, depth_case, depths[0]),
                 (0x5f57c, 0x85, depth_case, depths[1]),
                 (0x5f688, 7, rotation_case, rotations[0]),
                 (0x5f5f3, 0x45, normalization_case, norms[0]))
    for address, replacement, check, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            check(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(depths) + len(rotations) + len(norms), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
