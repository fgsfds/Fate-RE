"""Verify three Watcom slope queries against the linked DOS image and a numerical model."""
import argparse
from pathlib import Path
from struct import pack, pack_into, unpack

from check_ksqrt import oracle as square_root, table_value
from check_start_hook import image
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EIP,
    UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

DATA_BASE, SECTOR, WALL, SQRT_TABLE = 0x80000, 0x27c3a0, 0x2310a0, 0x1dfa60
TAIL, STACK, STOP = 0x4c944, 0x3f0000, 0x3ff000
PAIR_TAIL, OUTPUT = 0x548c8, 0x3e0000
COMMON = {'_sector': SECTOR, '_wall': WALL, '_sqrtable': SQRT_TABLE}
QUERIES = (
    ('getceilzofslope_', 0x5de70, 0),
    ('getflorzofslope_', 0x5df75, 1),
    ('getzsofslope_', 0x5e07a, None),
)
SAVED = dict(zip((UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP),
                 (0x13570001, 0x13570002, 0x13570003, 0x13570004)))
TABLE = [table_value(index) for index in range(2048)]
FUNCTIONS = {'finish_slope_height_': TAIL, 'finish_combined_height_': PAIR_TAIL}


def expected(height, flags, heinum, start, end, point, combined):
    """The paired query rounds the cross product before dividing the signed result."""
    if not flags & 2:
        return height
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = square_root(dx * dx + dy * dy, TABLE)
    if not length:
        return height
    cross = dx * (point[1] - start[1]) - dy * (point[0] - start[0])
    if combined:
        scaled = heinum * (cross >> 3)
        delta = abs(scaled) // (length << 5)
        return height + (-delta if scaled < 0 else delta)
    coefficient = (abs(heinum) << 15) // length
    if heinum < 0:
        coefficient = -coefficient
    return height + ((coefficient * cross) >> 23)


def execute(address, code, linked, combined, start, end, point, heights, flags, slopes):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(0x10000, 0x3f0000)
    machine.mem_write(address, code)
    tail = PAIR_TAIL if combined else TAIL
    machine.mem_write(tail, linked[tail:tail + 8])
    machine.mem_write(DATA_BASE + SQRT_TABLE, pack('<2048H', *TABLE))

    # Query sector 1. Its first wall and next corner are distinct, nonzero indices.
    sector = bytearray(40)
    pack_into('<hhiiHH', sector, 0, 3, 4, *heights, *flags)
    pack_into('<h', sector, 18, slopes[0])
    pack_into('<h', sector, 26, slopes[1])
    machine.mem_write(DATA_BASE + SECTOR + 40, bytes(sector))
    machine.mem_write(DATA_BASE + WALL + 3 * 32, pack('<iih', *start, 5))
    machine.mem_write(DATA_BASE + WALL + 5 * 32, pack('<ii', *end))
    for register, value in SAVED.items():
        machine.reg_write(register, value)
    machine.reg_write(UC_X86_REG_EAX, 0x24680001)
    machine.reg_write(UC_X86_REG_EDX, point[0] & 0xffffffff)
    machine.reg_write(UC_X86_REG_EBX, point[1] & 0xffffffff)
    machine.reg_write(UC_X86_REG_ESP, STACK)
    stack = pack('<I', STOP)
    if combined:
        machine.reg_write(UC_X86_REG_ECX, OUTPUT)
        stack += pack('<I', OUTPUT + 16)
        machine.mem_write(OUTPUT - 4, b'\xcc' * 28)
    machine.mem_write(STACK, stack + b'\xa5' * 16)
    inputs = [(DATA_BASE + base, machine.mem_read(DATA_BASE + base, count))
              for base, count in ((SECTOR, 80), (WALL, 6 * 32), (SQRT_TABLE, 4096))]
    machine.emu_start(address, STOP, count=500)
    assert machine.reg_read(UC_X86_REG_EIP) == STOP
    assert machine.reg_read(UC_X86_REG_ESP) == STACK + len(stack)
    assert machine.mem_read(STACK + len(stack), 16) == b'\xa5' * 16
    assert all(machine.mem_read(base, len(data)) == data for base, data in inputs)
    for register, value in SAVED.items():
        if register != UC_X86_REG_ECX or not combined:
            assert machine.reg_read(register) == value
    if combined:
        data = machine.mem_read(OUTPUT - 4, 28)
        assert data[:4] + data[8:20] + data[24:] == b'\xcc' * 20
        return unpack('<i12xi', data[4:24])
    return machine.reg_read(UC_X86_REG_EAX)


def check(exe, obj, pair):
    linked = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    scenarios = [
        ((100, 204), (116, 204), (101, 250), (-12000, 12100), (1, 0), (256, 128)),
        ((300, -200), (300, -200), (500, -201), (-6500, 6500), (2, 2), (1000, -1000)),
        ((-200, 100), (-193, 103), (-120, 250), (-900, 1400), (2, 2), (257, -511)),
        ((70, -80), (900, 250), (122, -180), (-1000, 1100), (2, 0), (-384, 512)),
        ((400, -250), (75, -120), (305, -99), (-123, 456), (0, 2), (384, 514)),
        ((-55, -25), (90, 20), (-10, -270), (-300, 300), (3, 3), (0, 0)),
        ((3, 2), (10, 5), (-20, -13), (201, 520), (0x8002, 0xfff2), (513, -515)),
        ((0, 0), (8, -1), (1, -1), (-1, 1), (0xfffd, 0x8002), (200, 257)),
    ]
    for symbol, address, plane in QUERIES:
        combined = plane is None
        blob, size, count = (pair, 301, 5) if combined else (obj, 261, 14)
        code, refs = bind_leaf_details(blob, symbol, COMMON, address=address, functions=FUNCTIONS)
        assert len(code) == size and len(refs) == count
        raw_offset = address + 0x25600
        assert code == exe[raw_offset:raw_offset + size]
        verify_leaf_relocations(code, refs, pointers, address)
        relocated = {name: DATA_BASE + offset for name, offset in COMMON.items()}
        code, _ = bind_leaf_details(blob, symbol, relocated, address=address, functions=FUNCTIONS)
        for start, end, point, heights, flags, slopes in scenarios:
            values = tuple(expected(h, f, s, start, end, point, combined)
                           for h, f, s in zip(heights, flags, slopes))
            wanted = values if combined else values[plane] & 0xffffffff
            for body in (code, linked[address:address + size]):
                actual = execute(address, body, linked, combined, start, end, point, heights, flags, slopes)
                assert actual == wanted, (symbol, start, end, point, actual, wanted)
    print('PASS: 823 exact bytes, 33 LE pointers, 24 slope scenarios for original and compiled code')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('pair', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes(), args.pair.read_bytes())
