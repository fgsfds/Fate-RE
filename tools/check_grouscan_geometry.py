"""Check sloped-plane first-wall geometry and its fixed-point view basis."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP,
)

from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, bind_leaf_details, verify_leaf_relocations

TILE, ENTRY, END = 0x5F31E, 0x5F351, 0x5F468
SYMBOL = 'grouscan_tile_geometry_'
STACK, SECTOR, WALL, POINT2 = 0x3F0000, 6, 13, 41
MASK = 0xFFFFFFFF


@dataclass(frozen=True)
class Case:
    name: str
    dx: int
    dy: int
    slope: int
    table_root: int
    x_ray: int
    y_ray: int
    scale: int


CASES = (
    Case('low exponent and positive slope', 16, 12, 819, 0x5000, 12015, 7000, 134500),
    Case('scaled index and negative slope', 192, -53, -1234, 0x4400, -13000, 2700, 221900),
    Case('degenerate wall and zero root', 0, 0, 15, 0, 4000, -8200, 162200),
    Case('flat z along a negative wall vector', -90, -125, 0, 0x4200, 15000, -7100, 162200),
)


def float_bits(value):
    return unpack('<I', pack('<f', value))[0]


def run_case(code, case, start):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3F0000)
    cpu.mem_write(start, code)

    def address(name, offset=0):
        return DS + DATA_OFFSETS['_' + name] + offset

    def put(addr, value, fmt='i'):
        cpu.mem_write(addr, pack('<' + fmt, value))

    def get(addr):
        return unpack('<i', cpu.mem_read(addr, 4))[0]

    sector_ptr = address('sector', SECTOR * 40)
    wall_ptr = address('wall', WALL * 32)
    next_ptr = address('wall', POINT2 * 32)
    put(sector_ptr, WALL, 'h')
    put(wall_ptr, 931)
    put(wall_ptr + 4, 738)
    put(wall_ptr + 8, POINT2, 'h')
    put(next_ptr, 931 + case.dx)
    put(next_ptr + 4, 738 + case.dy)
    put(STACK + 0x1C, case.slope)
    put(address('view_ray_x'), case.x_ray)
    put(address('view_ray_y'), case.y_ray)
    put(address('view_width_reciprocal'), case.scale)

    squared = case.dx * case.dx + case.dy * case.dy
    exponent = max(0, (float_bits(squared) >> 24) - 0x44)
    root_index = squared >> (2 * exponent)
    put(address('sqrtable', root_index * 2), case.table_root, 'H')
    length = (case.table_root << exponent) >> 10

    bits = float_bits(length)
    reciprocal_index = (bits & 0x7FF000) >> 10
    reciprocal_exponent = ((bits - 0x3F800000) & MASK) >> 23
    table_reciprocal = 0x614F128
    put(address('reciptable', reciprocal_index), table_reciprocal)
    reciprocal = table_reciprocal >> (reciprocal_exponent & 31)
    slope_scale = (reciprocal * case.slope) >> 21

    cpu.reg_write(UC_X86_REG_EBP, sector_ptr)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.emu_start(start, start + len(code), count=1000)
    assert cpu.reg_read(UC_X86_REG_EIP) == start + len(code)
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK
    assert cpu.reg_read(UC_X86_REG_EBP) == sector_ptr
    assert cpu.reg_read(UC_X86_REG_ECX) == reciprocal
    assert cpu.reg_read(UC_X86_REG_EBX) == case.scale
    assert get(STACK + 0x30) == wall_ptr
    assert get(STACK + 0x2C) == case.dx * slope_scale
    assert get(STACK + 0x24) == case.dy * slope_scale
    assert get(address('sqrt_float_bits')) == bits
    assert get(address('slope_view_axis_x')) == -((case.y_ray * case.scale) >> 19)
    assert get(address('slope_view_axis_y')) == (case.x_ray * case.scale) >> 19


def tile_geometry(executable, obj, original):
    raw = TILE + 0x25600
    code, fields = bind_leaf_details(obj, SYMBOL, DATA_OFFSETS, address=TILE)
    assert len(code) == END - TILE and code == executable[raw:raw + len(code)]
    assert len(fields) == 27 and sum(site < ENTRY - TILE for site in fields) == 6
    verify_leaf_relocations(code, fields, read_le_fixups(executable)['pointers'], TILE)
    loaded = {name: address + DS for name, address in DATA_OFFSETS.items()}
    body, _ = bind_leaf_details(obj, SYMBOL, loaded, address=TILE)
    assert body == original[TILE:END]
    return body


def check(executable, obj):
    body = tile_geometry(executable, obj, image(executable))[ENTRY - TILE:]
    # All references are absolute DATA. Internal control flow moves with CODE.
    for start in (ENTRY, 0x330000):
        for case in CASES:
            try:
                run_case(body, case, start)
            except AssertionError as error:
                raise AssertionError(f'{start:#x}: {case.name}: {error}') from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path, help='Pinned or byte-identical FATE.EXE')
    parser.add_argument('object', type=Path, help='Watcom object containing slope scan geometry')
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
    print(f'PASS: {END - TILE} tile and geometry bytes, 27 LE relocations, '
          f'{len(CASES)} wall cases at each of two addresses')


if __name__ == '__main__':
    main()
