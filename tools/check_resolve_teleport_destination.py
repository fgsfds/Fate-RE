"""Verify teleport destination selection, coordinates, and positioned sound calls."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from standalone_fixture import verify_standalone

SYMBOL = 'resolve_teleport_destination_'
ENTRY, SIZE, DATA_BASE = 0x2e7f7, 501, 0x80000
STACK, STOP, COORDS, PRIVATE = 0x3e0000, 0x3ff000, 0x380000, 0x360000
X, Y, Z, ANGLE, SECTOR = (COORDS + 4 * i for i in range(5))
PRESERVED = (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
OFFSETS = {
    '_teleport_sound_name': 0x5a8, '_teleport_sectors': 0x1ccac, '_teleport_count': 0x7dece,
    '_teleport_wall_x': 0x2310a0, '_teleport_wall_y': 0x2310a4, '_teleport_wall_next': 0x2310a8,
    '_teleport_wall_link': 0x2310ac, '_teleport_sector_wall_starts': 0x27c3a0,
    '_teleport_sector_wall_counts': 0x27c3a2, '_teleport_sector_floors': 0x27c3a8,
    '_teleport_sector_tags': 0x27c3c4,
}
DATA = {name: DATA_BASE + offset for name, offset in OFFSETS.items()}
OBJECT_DATA = {
    '_teleport_sound_name': 0x5a8, '_teleport_sectors': 0x1ccac, '_teleport_count': 0x7dece,
    '_sector': 0x27c3a0, '_wall': 0x2310a0,
}
CALLBACKS = {'updatesector_': 0x542c4, 'getangle_': 0x4c94c, 'krand_': 0x562e5, 'play_positioned_sound_': 0x34f76}


def signed(value):
    return value - 0x100000000 if value & 0x80000000 else value


def exercise(body, start, destinations, expected_sector, negative, fallback=None, wrap=False, *, entry=ENTRY):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0x10000, 0x3f0000)
    cpu.mem_write(entry, body)
    cpu.mem_write(X, pack('<iiihxxh', 1200, -360, 77, 41, start))

    def read(address, fmt):
        return unpack(fmt, cpu.mem_read(address, len(pack(fmt, 0))))[0]

    def put(field, fmt, value, offset=0):
        cpu.mem_write(DATA[field] + offset, pack(fmt, value))

    put('_teleport_count', '<h', len(destinations))
    for i, sector in enumerate(destinations):
        put('_teleport_sectors', '<h', sector, 2 * i)
    for sector, tag in ((1, 0x201), (2, 0x50f), (3, 0x101), (4, 0x401)):
        put('_teleport_sector_tags', '<h', tag, 40 * sector)
        put('_teleport_sector_wall_starts', '<h', 10, 40 * sector)
        put('_teleport_sector_wall_counts', '<h', 3, 40 * sector)
        put('_teleport_sector_floors', '<i', 0x3000 + 200 * sector, 40 * sector)
    sign = -1 if negative else 1
    walls = ((9, 21, 11, 3), (-6, 3, 12, 1), (6, 1, 10, -1))
    if wrap:
        walls = ((0x7fffffff, -0x80000000, 11, 3), (0x7fffffff, -0x80000000, 12, 1), (4, -5, 10, -1))
    if fallback is not None:
        # No linked wall leaves the search index in use as a wall number.
        put('_teleport_wall_x', '<i', -9, 32 * fallback)
        put('_teleport_wall_y', '<i', 29, 32 * fallback)
        put('_teleport_wall_next', '<h', 7, 32 * fallback)
        put('_teleport_wall_x', '<i', -4, 32 * 7)
        put('_teleport_wall_y', '<i', -6, 32 * 7)
    for i, (x, y, point, link) in enumerate(walls, 10):
        put('_teleport_wall_x', '<i', sign * x, 32 * i)
        put('_teleport_wall_y', '<i', y, 32 * i)
        put('_teleport_wall_next', '<h', point, 32 * i)
        put('_teleport_wall_link', '<h', link if fallback is None else -1, 32 * i)

    calls = []
    rolls = iter((0x182, 0x4ff))

    def record(machine, address, _size, _data):
        eax, edx, ebx, ecx = (machine.reg_read(reg) for reg in
                              (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX))
        if address == CALLBACKS['updatesector_']:
            assert ebx == SECTOR
            calls.append(('sector', signed(eax), signed(edx), read(ebx, '<h')))
            cpu.mem_write(ebx, pack('<h', 9))
        elif address == CALLBACKS['getangle_']:
            calls.append(('angle', signed(eax), signed(edx)))
            machine.reg_write(UC_X86_REG_EAX, 0x329)
        elif address == CALLBACKS['krand_']:
            calls.append(('random',))
            machine.reg_write(UC_X86_REG_EAX, next(rolls))
        elif address == CALLBACKS['play_positioned_sound_']:
            stack = machine.reg_read(UC_X86_REG_ESP)
            assert eax == DATA['_teleport_sound_name'] and read(stack + 8, '<I') == 0
            y_ptr = read(stack + 4, '<I')
            calls.append(('sound', edx, ebx, read(ecx, '<i'), read(y_ptr, '<i')))

    for name, address in CALLBACKS.items():
        code = b'\xc2\x08\x00' if name == 'play_positioned_sound_' else b'\xc3'
        cpu.mem_write(address, code)
        cpu.hook_add(UC_HOOK_CODE, record, begin=address, end=address)

    for register, value in ((UC_X86_REG_EAX, X), (UC_X86_REG_EDX, Y), (UC_X86_REG_EBX, Z),
                            (UC_X86_REG_ECX, ANGLE), (UC_X86_REG_ESP, STACK)):
        cpu.reg_write(register, value)
    for i, register in enumerate(PRESERVED, 1):
        cpu.reg_write(register, 0xaa550000 | i)
    cpu.mem_write(STACK, pack('<II', STOP, SECTOR) + b'\xa5' * 16)
    cpu.emu_start(entry, STOP, count=900)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 8
    assert cpu.mem_read(STACK + 8, 16) == b'\xa5' * 16
    for i, register in enumerate(PRESERVED, 1):
        assert cpu.reg_read(register) == 0xaa550000 | i

    expected_x, expected_y = (0, -1) if wrap else (sign * 3, 8)
    direction = (-expected_x, -6)
    if fallback is not None:
        direction = (-7 - expected_x, 11 - expected_y)
    if wrap:
        # Both sums wrap before division, and a negative midpoint shifts down.
        direction = (-1073741823, 1073741822)
    assert read(X, '<i') == expected_x and read(Y, '<i') == expected_y
    assert read(Z, '<i') == 0x1000 + 200 * expected_sector
    assert read(ANGLE, '<h') == 0x329 and read(SECTOR, '<h') == 9
    expected = [('sector', expected_x, expected_y, expected_sector), ('angle', *direction), ('random',),
                ('sound', 0xbc2, 0xc0, 1200, -360), ('random',), ('sound', 0x103f, 0x100, expected_x, expected_y)]
    assert calls == expected, (calls, expected)


def check(executable, obj):
    counts = {'_teleport_sectors': 3, '_teleport_count': 2, '_sector': 5, '_wall': 8, '_teleport_sound_name': 2}
    calls = ['updatesector_', 'getangle_', 'krand_', 'play_positioned_sound_', 'krand_', 'play_positioned_sound_']
    bodies = verify_standalone(executable, obj, SYMBOL, ENTRY, SIZE, offsets=OBJECT_DATA, counts=counts,
                               functions=CALLBACKS, calls=calls, private=PRIVATE)

    scenarios = (
        (1, [1, 2, 3], 3, False),
        (3, [1, 2, 3], 1, True),
        (4, [1, 2, 3], 4, False),
        (2, [1, 2, 3], 2, True),
        (4, [], 4, True),
        (1, [1, 2, 3], 3, False, 2),
        (4, [1, 2, 3], 4, True, 3),
        (3, [1, 2, 3], 1, False, None, True),
    )
    for body, entry in bodies:
        for scenario in scenarios:
            exercise(body, *scenario, entry=entry)
    print(f'PASS: {SIZE} exact bytes, {sum(counts.values())} LE relocations, {len(scenarios)} teleport scenarios at both load addresses')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
