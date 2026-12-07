"""Check sloped-plane raster startup, visibility scaling, and the initial shade list."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_fillpolygon_edges import FRAME
from check_fillpolygon_spans import engine
from check_start_hook import DS, image
from unicorn import UcError, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                             UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP)

CASES = ((0, 0, 412139, 64999), (1, 192, 891927, -50172),
         (1, 241, -82741, 26082))

def put(cpu, address, value):
    cpu.mem_write(address, pack("<I", value & 0xffffffff))

def get(cpu, address):
    return unpack("<i", cpu.mem_read(address, 4))[0]

def raster_startup(memory, floor, sector_vis, zd, depth_step):
    cpu = engine(memory)
    sector, col, tile, pal = DS + 0x27c3a0 + 40 * 9, 37, 82, 21
    base_vis, plane_distance, scale, projection, depth = 7613, 99718, 65804, 77131, 176530
    height, stride, tile_bits, tile_address, palette = 201, 642, 0x76, 826371, 842241
    ceiling_top, sprite_top = 25, 41
    for off, value in ((0x286a8c, zd), (0x286a9c, base_vis), (0x286b14, scale), (0x286adc, pal),
                       (0x203ca0 + pal*4, palette), (0x286bb4, stride), (0x1ffca0 + tile*4, tile_address),
                       (0x286b00, projection), (0x286a70, depth_step), (0x286af4, height), (0x286a60, depth)):
        put(cpu, DS + off, value)
    cpu.mem_write(DS + 0x289144, pack("<h", tile))
    cpu.mem_write(DS + 0x1e5fe0 + tile, bytes([tile_bits]))
    cpu.mem_write(DS + 0x19e6e0 + col*2, pack("<h", ceiling_top))
    cpu.mem_write(DS + 0x19f360 + col*2, pack("<h", sprite_top))
    cpu.mem_write(sector + 32, bytes([sector_vis]))
    put(cpu, FRAME + 4, col)
    put(cpu, FRAME + 0x28, plane_distance)
    cpu.mem_write(FRAME + 0x64, bytes([floor]))
    cpu.reg_write(UC_X86_REG_EBP, sector)
    calls = []

    def setup(emu, _address, _size, _user):
        sp = emu.reg_read(UC_X86_REG_ESP)
        ret, = unpack("<I", emu.mem_read(sp, 4))
        calls.append((ret, *(emu.reg_read(reg) for reg in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX))))

    cpu.hook_add(UC_HOOK_CODE, setup, begin=0x74f20, end=0x74f20)
    cpu.emu_start(0x5f9d7, 0x5fb65, count=250)
    assert cpu.reg_read(UC_X86_REG_EIP) == 0x5fb65
    assert cpu.reg_read(UC_X86_REG_ESP) == FRAME
    assert cpu.reg_read(UC_X86_REG_EAX) == col
    assert calls == [(0x5fa84, 0x706, tile_address, (-stride) & 0xffffffff)]
    assert get(cpu, DS + 0x286aa4) == -(zd >> 13)
    _, packed_shifts, texture, negative_stride = calls[0]
    x_shift, y_shift = packed_shifts & 255, (packed_shifts >> 8) & 255
    assert get(cpu, 0x7503a) == texture
    assert (get(cpu, 0x75033) & 0xffffffff) == negative_stride
    assert get(cpu, 0x74f8c) == (-negative_stride) & 0xffffffff
    assert get(cpu, 0x7502b) == (((1 << x_shift) - 1) << y_shift)
    assert cpu.mem_read(0x75028, 1)[0] == (-y_shift) & 255
    assert cpu.mem_read(0x75023, 1)[0] == ((-y_shift - x_shift) & 255)
    expected_float = unpack("<I", pack("<f", get(cpu, DS + 0x286aa4)))[0]
    assert (get(cpu, DS + 0x286aa8) & 0xffffffff) == expected_float
    vis = (base_vis * ((sector_vis + 16) & 255) >> 4) if sector_vis else base_vis
    assert get(cpu, DS + 0x286ab8) == ((vis * plane_distance >> 13) * scale >> 16)
    step = depth_step * projection >> 16
    bias = 0x20000 if step > 0 else (0x7fc - height) << 15
    top = max(ceiling_top, sprite_top) if floor else ceiling_top
    near = (top * zd >> 16) + (depth >> 6) + abs(zd >> 16)
    shade = DS + 0x1e0a60 + 4 * (top + (bias >> 15))
    expected = ((0x10, step), (0x3c, bias), (0x40, top), (0x50, zd >> 16), (0x54, palette),
                (0x58, near + (zd >> 16)), (0x5c, near), (0x60, shade + 4))
    assert tuple(get(cpu, FRAME + off) for off, _ in expected) == tuple(val for _, val in expected)
    assert cpu.reg_read(UC_X86_REG_EBP) == shade

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = image(args.exe.read_bytes())
    for case in CASES:
        raster_startup(raw, *case)
    mutations = ((0x5fa04, 17, CASES[1]), (0x5fab4, 0xfb, CASES[1]), (0x5fad1, 0x74, CASES[0]))
    for address, replacement, case in mutations:
        altered = bytearray(raw)
        assert altered[address] != replacement
        altered[address] = replacement
        try:
            raster_startup(bytes(altered), *case)
        except (AssertionError, UcError):
            continue
        raise AssertionError(f"Fixture accepted mutation at {address:#x}")
    result = json.dumps(dict(status="PASS", cases=len(CASES), mutations=len(mutations)))
    args.output.write_text(result + "\n", encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
