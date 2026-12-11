"""Check the C-generated signed waypoint-index conversion."""
import argparse
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDI,
                               UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_ESP)
from verify_c_leaf import parsed_leaf_object

CODE = 0x00100000
STACK = 0x00700000
INDEX_PUBLIC = 'sign_extend_waypoint_index_'
SCALE_PUBLIC = 'double_waypoint_index_'
SECTOR_PUBLIC = 'sign_extend_waypoint_sector_'
INDEX_OFFSET = 0x3f4d5
SCALE_OFFSET = 0x3f4dc
SECTOR_OFFSET = 0x3f4f0
ORIGIN_SECTOR_PUBLIC = 'read_origin_sector_'
ORIGIN_SECTOR_OFFSET = 0x3f510
INDEX_BYTES = bytes.fromhex('0f bf c6')
SCALE_BYTES = bytes.fromhex('8d 3c 00')
SECTOR_BYTES = bytes.fromhex('0f bf d7')
ORIGIN_SECTOR_BYTES = bytes.fromhex('0f bf 4c 24 24')


def public_code(object_path, public):
    segments, publics, _, _, _ = parsed_leaf_object(Path(object_path).read_bytes())
    found = [(segment, offset) for segment, offset, name in publics if name == public]
    if len(found) != 1:
        raise ValueError(f'expected one {public} compiler public')
    segment, offset = found[0]
    code = segments[segment]['data']
    end = min((at for seg, at, _ in publics if seg == segment and at > offset),
              default=len(code))
    return code[offset:end]


def check(value):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(CODE, 0x1000)
    machine.mem_write(CODE, INDEX_BYTES)
    machine.reg_write(UC_X86_REG_ESI, 0xa5a50000 | value)
    machine.reg_write(UC_X86_REG_EAX, 0x12345678)
    machine.emu_start(CODE, CODE + len(INDEX_BYTES), count=1)
    expected = value if value < 0x8000 else value - 0x10000
    if machine.reg_read(UC_X86_REG_EAX) != expected & 0xffffffff:
        raise AssertionError(f'index {value:#06x}: sign extension differs')
    if machine.reg_read(UC_X86_REG_ESI) != 0xa5a50000 | value:
        raise AssertionError(f'index {value:#06x}: source ESI changed')


def check_scale(value):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(CODE, 0x1000)
    machine.mem_write(CODE, SCALE_BYTES)
    machine.reg_write(UC_X86_REG_EAX, value)
    machine.reg_write(UC_X86_REG_EDI, 0x12345678)
    machine.emu_start(CODE, CODE + len(SCALE_BYTES), count=1)
    if machine.reg_read(UC_X86_REG_EDI) != (value * 2) & 0xffffffff:
        raise AssertionError(f'index {value:#010x}: doubled EDI offset differs')
    if machine.reg_read(UC_X86_REG_EAX) != value:
        raise AssertionError(f'index {value:#010x}: source EAX changed')


def check_sector(value):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(CODE, 0x1000)
    machine.mem_write(CODE, SECTOR_BYTES)
    machine.reg_write(UC_X86_REG_EDI, 0x5a5a0000 | value)
    machine.reg_write(UC_X86_REG_EDX, 0x12345678)
    machine.emu_start(CODE, CODE + len(SECTOR_BYTES), count=1)
    expected = value if value < 0x8000 else value - 0x10000
    if machine.reg_read(UC_X86_REG_EDX) != expected & 0xffffffff:
        raise AssertionError(f'sector {value:#06x}: sign extension differs')
    if machine.reg_read(UC_X86_REG_EDI) != 0x5a5a0000 | value:
        raise AssertionError(f'sector {value:#06x}: source EDI changed')


def check_origin_sector(value):
    machine = Uc(UC_ARCH_X86, UC_MODE_32)
    machine.mem_map(CODE, 0x1000)
    machine.mem_map(STACK, 0x1000)
    machine.mem_write(CODE, ORIGIN_SECTOR_BYTES)
    esp = STACK + 0x800
    machine.mem_write(esp + 0x24, value.to_bytes(2, 'little'))
    machine.reg_write(UC_X86_REG_ESP, esp)
    machine.reg_write(UC_X86_REG_ECX, 0x12345678)
    machine.emu_start(CODE, CODE + len(ORIGIN_SECTOR_BYTES), count=1)
    expected = value if value < 0x8000 else value - 0x10000
    if machine.reg_read(UC_X86_REG_ECX) != expected & 0xffffffff:
        raise AssertionError(f'origin sector {value:#06x}: sign extension differs')
    if machine.reg_read(UC_X86_REG_ESP) != esp:
        raise AssertionError('origin sector load changed ESP')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    exe = args.executable.read_bytes()
    if exe[INDEX_OFFSET:INDEX_OFFSET + len(INDEX_BYTES)] != INDEX_BYTES:
        raise AssertionError('pinned executable waypoint sign conversion differs')
    if exe[SCALE_OFFSET:SCALE_OFFSET + len(SCALE_BYTES)] != SCALE_BYTES:
        raise AssertionError('pinned executable waypoint scale differs')
    if exe[SECTOR_OFFSET:SECTOR_OFFSET + len(SECTOR_BYTES)] != SECTOR_BYTES:
        raise AssertionError('pinned executable waypoint sector conversion differs')
    if exe[ORIGIN_SECTOR_OFFSET:ORIGIN_SECTOR_OFFSET + len(ORIGIN_SECTOR_BYTES)] != ORIGIN_SECTOR_BYTES:
        raise AssertionError('pinned executable origin-sector load differs')
    index_code = public_code(args.object, INDEX_PUBLIC)
    if not index_code.startswith(INDEX_BYTES):
        raise AssertionError(f'Watcom C emitted {index_code.hex(" ")}, expected prefix {INDEX_BYTES.hex(" ")}')
    scale_code = public_code(args.object, SCALE_PUBLIC)
    if not scale_code.startswith(SCALE_BYTES):
        raise AssertionError(f'Watcom C emitted {scale_code.hex(" ")}, expected prefix {SCALE_BYTES.hex(" ")}')
    sector_code = public_code(args.object, SECTOR_PUBLIC)
    if not sector_code.startswith(SECTOR_BYTES):
        raise AssertionError(f'Watcom C emitted {sector_code.hex(" ")}, expected prefix {SECTOR_BYTES.hex(" ")}')
    origin_sector_code = public_code(args.object, ORIGIN_SECTOR_PUBLIC)
    if not origin_sector_code.startswith(ORIGIN_SECTOR_BYTES):
        raise AssertionError(f'Watcom C emitted {origin_sector_code.hex(" ")}, expected prefix {ORIGIN_SECTOR_BYTES.hex(" ")}')
    for value in (0, 1, 0x7fff, 0x8000, 0xffff):
        check(value)
    for value in (0, 1, 0x7fff, 0x80000000, 0xffffffff):
        check_scale(value)
    for value in (0, 1, 0x7fff, 0x8000, 0xffff):
        check_sector(value)
        check_origin_sector(value)
    print('PASS: exact waypoint operations and origin load; twenty register cases verified')


if __name__ == '__main__':
    main()
