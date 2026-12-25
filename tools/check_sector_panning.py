"""Verify sector panning for every original jump-table entry."""
import argparse
from pathlib import Path
from struct import pack, unpack_from

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_EDX,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

import sector_panning_layout as layout
from bind_melee_group import bind_switch_group
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details,
    verify_leaf_relocations,
)

ENTRY = layout.ENTRY
RAW = ENTRY + 0x25600
TABLE = layout.BASE - 0x10000
STACK, STOP = 0x3f0000, 0x3ff000
PAN_FIELDS = ('_pan_floor_x', '_pan_floor_y', '_pan_ceiling_x', '_pan_ceiling_y')
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI)


def check_case(code, destinations, clock, count):
    emulator = Uc(UC_ARCH_X86, UC_MODE_32)
    emulator.mem_map(0, 0x400000)
    emulator.mem_write(ENTRY, code)
    emulator.mem_write(TABLE, pack('<12I', *destinations))
    emulator.mem_write(STACK, pack('<I', STOP))
    emulator.reg_write(UC_X86_REG_ESP, STACK)
    for index, register in enumerate(SAVED):
        emulator.reg_write(register, 0x12340000 + index)
    data = DATA_OFFSETS
    emulator.mem_write(data['_pan_clock'], pack('<i', clock))
    emulator.mem_write(data['_pan_sector_count'], pack('<h', count))
    emulator.mem_write(data['_pan_sectors'], pack('<15h', *range(15)))

    slow, normal, fast = (clock >> 2) & 255, clock & 255, (clock << 2) & 255
    ceiling_slow = (clock >> 4) & 255
    updates = (
        {0: slow}, {0: normal}, {0: fast},
        {1: slow}, {1: normal}, {1: fast, 2: ceiling_slow},
        {2: ceiling_slow}, {2: normal}, {2: fast},
        {3: ceiling_slow}, {3: normal}, {3: fast},
    )
    tags = (18, *range(18, 30), 17, 30)
    for index, tag in enumerate(tags):
        emulator.mem_write(data['_pan_sector_tag'] + index * 40, pack('<h', tag))
        for field, name in enumerate(PAN_FIELDS):
            emulator.mem_write(data[name] + index * 40, bytes((0xa0 + field,)))
    emulator.emu_start(ENTRY, STOP, count=1000)
    assert emulator.reg_read(UC_X86_REG_EIP) == STOP
    assert emulator.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert tuple(emulator.reg_read(reg) for reg in SAVED) == tuple(0x12340000 + i for i in range(5))
    for index, tag in enumerate(tags):
        actual = tuple(emulator.mem_read(data[name] + index * 40, 1)[0] for name in PAN_FIELDS)
        expected = [0xa0, 0xa1, 0xa2, 0xa3]
        if 1 <= index <= count and 18 <= tag <= 29:
            for field, value in updates[tag - 18].items():
                expected[field] = value
        assert actual == tuple(expected), (clock, count, index, actual, expected)


def exercise(group):
    destinations = [value + 0x10000 for value in unpack_from('<12I', group)]
    scenarios = ((0x12b, 14), (-19, 14), (0x12b, 0), (7, -1), (0, 1),
                 (0x7fffffff, 14), (-0x80000000, 14), (0xff, 6), (0x400, 12))
    for clock, count in scenarios:
        check_case(group[48:], destinations, clock, count)
    return len(scenarios)


def check_generated(module, blob):
    group = module.bind(blob)[0]
    assert len(group) == layout.SIZE + layout.LENGTH
    print(f'PASS: generated panning table and code, {exercise(group)} scenarios')


def boundaries(code):
    edges = {i.address for i in Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, 0)}
    return edges | {len(code)}


def check(executable, build):
    pointers = read_le_fixups(executable)['pointers']
    blobs = {unit: (build / (unit + '.obj')).read_bytes() for unit in layout.PUBLICS}
    edges = {}
    for unit, (public, size, _) in layout.PUBLICS.items():
        # Run the whole compiler control with its own table before selecting spans.
        group, _, slots, calls = bind_switch_group(
            blobs[unit], base=layout.BASE, loaded=False, symbol=public,
            prefix_size=layout.SIZE, data_targets=DATA_OFFSETS, call_targets={})
        assert len(group) == layout.SIZE + size and not calls and len(slots) == 13
        edges[unit] = boundaries(group[layout.SIZE:])
        assert all(slots[off] - TABLE - layout.SIZE in edges[unit] - {size}
                   for off in range(0, layout.SIZE, 4))
        scenarios = exercise(group)

    table, _, targets, _ = layout.bind(blobs[layout.OWNER])
    assert len(targets) == 12 and table == executable[RAW - layout.SIZE:RAW]
    verify_leaf_relocations(table, targets, pointers, layout.BASE, code_bindings=targets)
    expected = executable[RAW:RAW + layout.LENGTH]
    native = boundaries(expected)
    restored = bytearray()
    sites = len(targets)
    for symbol, unit, start, source, count in layout.placements():
        assert start == len(restored) and {start, start + count} <= native
        assert {source, source + count} <= edges[unit]
        codes = {}
        part, refs = bind_leaf_details(blobs[unit], symbol, DATA_OFFSETS,
                                       address=ENTRY + start, functions=FUNCTION_ADDRESSES,
                                       code_bindings=codes)
        assert part == expected[start:start + count], symbol
        verify_leaf_relocations(part, refs, pointers, ENTRY + start, code_bindings=codes)
        restored.extend(part)
        sites += len(refs)
    assert restored == expected and sites == 30
    exercise(table + bytes(restored))
    print(f'PASS: sector panning, {sites} LE sites, {scenarios} scenarios on '
          f'{len(blobs)} complete controls and the placed loop')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)


if __name__ == '__main__':
    main()
