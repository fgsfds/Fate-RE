"""Exercise Build's segment and ray tests with independent expected fractions."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP, UC_X86_REG_EBP, UC_X86_REG_EIP,
)

from check_start_hook import image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, verify_leaf_relocations,
)


STACK, STOP, OUTPUT = 0x3ff000, 0x3fff00, 0x3fe000
SAVED = (UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
ARGS = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)

# Origin, direction, wall endpoints, expected ray parameter. A segment
# excludes t >= 1. Both routines exclude the wall's second endpoint.
CASES = (
    ('forward', (1, 2, 3), (10, 0, 8), (6, -2, 6, 7), (1, 2)),
    ('reversed wall', (1, 2, 3), (10, 0, 8), (6, 7, 6, -2), (1, 2)),
    ('negative direction', (7, 2, 3), (-9, 0, -7), (4, 0, 4, 6), (1, 3)),
    ('vertical', (2, -5, -1), (0, 9, 4), (-1, 1, 8, 1), (2, 3)),
    ('diagonal', (-5, 3, 20), (10, -6, -17), (-2, -2, 2, 2), (1, 2)),
    ('precision', (0, 0, 0), (3, 0, 1000000), (1, -1, 1, 1), (1, 3)),
    ('origin', (4, 0, -2), (2, 0, 5), (4, 5, 4, -1), (0, 1)),
    ('segment end', (1, 0, 0), (3, 0, 1), (4, -2, 4, 2), (1, 1)),
    ('past segment', (0, 0, 1), (2, 0, 3), (5, 1, 5, -1), (5, 2)),
    ('wall start', (0, 0, 1), (8, 0, 2), (3, 0, 3, 4), (3, 8)),
    ('wall end', (0, 0, 1), (8, 0, 2), (3, 4, 3, 0), None),
    ('behind', (1, 0, 0), (5, 0, 0), (-1, -2, -1, 2), None),
    ('outside wall', (0, 0, 1), (4, 0, 0), (2, 1, 2, 4), None),
    ('parallel', (0, 0, 0), (5, 0, 0), (1, 3, 8, 3), None),
    ('collinear', (0, 0, 0), (5, 0, 0), (1, 0, 8, 0), None),
    ('point wall', (0, 0, 0), (5, 0, 0), (1, 0, 1, 0), None),
    ('zero direction', (0, 0, 0), (0, 0, 5), (0, 1, 0, -1), None),
)


def run_case(machine, entry, ray, origin, delta, wall, ratio):
    second = delta if ray else tuple(a + b for a, b in zip(origin, delta))
    arguments = origin + second + wall + (OUTPUT, OUTPUT + 4, OUTPUT + 8)
    for i, reg in enumerate(SAVED):
        machine.reg_write(reg, 0x123400 + i)
    for reg, value in zip(ARGS, arguments):
        machine.reg_write(reg, value & 0xffffffff)
    machine.reg_write(UC_X86_REG_ESP, STACK)
    machine.mem_write(STACK, pack('<I9i', STOP, *arguments[4:]))
    result = b'\xcd' * 12
    machine.mem_write(OUTPUT - 4, b'left' + result + b'edge')
    machine.emu_start(entry, STOP, count=256)
    hit = ratio is not None and (ray or ratio[0] < ratio[1])
    if hit:
        bits = 16 if ray else 24
        fraction = (ratio[0] << bits) // ratio[1]
        result = pack('<3i', *(a + ((b * fraction) >> bits) for a, b in zip(origin, delta)))
    assert machine.reg_read(UC_X86_REG_EIP) == STOP
    assert machine.reg_read(UC_X86_REG_ESP) == STACK + 40
    assert machine.reg_read(UC_X86_REG_EAX) == int(hit)
    assert machine.mem_read(OUTPUT - 4, 20) == b'left' + result + b'edge'
    assert all(machine.reg_read(reg) == 0x123400 + i for i, reg in enumerate(SAVED))


def check(executable, line, ray):
    original = image(executable)
    pointers = read_le_fixups(executable)['pointers']
    for symbol, obj in [('lintersect_', line), ('rintersect_', ray)]:
        raw, size = LEAVES[symbol]
        entry = FUNCTION_ADDRESSES[symbol]
        code, bindings = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=entry, functions=FUNCTION_ADDRESSES)
        assert len(code) == size and code == executable[raw:raw + size]
        verify_leaf_relocations(code, bindings, pointers, entry)
        for label, source in [('original', original[entry:entry + size]), ('restored', code)]:
            machine = Uc(UC_ARCH_X86, UC_MODE_32)
            machine.mem_map(0x10000, 0x3f0000)
            machine.mem_write(0x10000, original[0x10000:])
            machine.mem_write(entry, source)
            for name, *case in CASES:
                try:
                    run_case(machine, entry, symbol == 'rintersect_', *case)
                except AssertionError as error:
                    raise AssertionError(f'{label} {symbol} {name} failed') from error


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('executable', 'line', 'ray'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.line.read_bytes(), args.ray.read_bytes())
    print(f'PASS: {len(CASES)} segment and {len(CASES)} ray cases per image')
