"""Compare grouped interpolation units with the demo and a signed fixed-point model."""
from argparse import ArgumentParser
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from check_start_hook import image
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations


ROUTINES = (
    ('setinterpolation_', 0x344e4, 70, 6),
    ('stopinterpolation_', 0x3452a, 95, 11),
    ('updateinterpolations_', 0x34589, 35, 3),
    ('dointerpolations_', 0x345ac, 94, 7),
    ('restoreinterpolations_', 0x3460a, 35, 3),
)
DATA = {
    '_numinterpolations': 0x3cf2, '_startofdynamicinterpolations': 0x3cf6,
    '_curipos': 0x2cb6c, '_oldipos': 0x1f9fc, '_bakipos': 0x1e7fc, '_smoothratio': 0x770bc,
}
BASE, VALUES, STACK, STOP = 0x80000, 0x180000, 0x1f0000, 0x1ff000
SAVED = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
         UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)


def words(*values):
    return pack('<' + 'i' * len(values), *values)


def bodies(exe, simulation, drawing):
    linked = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    original, compiled = {}, {}
    for index, (name, address, size, count) in enumerate(ROUTINES):
        blob = simulation if index < 3 else drawing
        code, refs = bind_leaf_details(blob, name, DATA, address=address)
        raw = address + 0x25600
        assert code == exe[raw:raw + size] and len(refs) == count
        verify_leaf_relocations(code, refs, pointers, address)
        original[address] = linked[address:address + size]
        compiled[address], _ = bind_leaf_details(
            blob, name, {k: BASE + v for k, v in DATA.items()}, address=address)
        assert original[address] == compiled[address]
    return original, compiled


def signed_word(value):
    return (value + 0x80000000) % 0x100000000 - 0x80000000


def exercise(code, ratio, old, live):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0x10000, 0x1f0000)
    for address, data in code.items():
        uc.mem_write(address, data)

    def call(index, argument=0):
        for i, register in enumerate(SAVED):
            uc.reg_write(register, 0x13570001 + i)
        uc.reg_write(UC_X86_REG_EAX, argument)
        uc.reg_write(UC_X86_REG_ESP, STACK)
        uc.mem_write(STACK, words(STOP) + b'\xa5' * 12)
        uc.emu_start(ROUTINES[index][1], STOP, count=30000)
        assert uc.reg_read(UC_X86_REG_EIP) == STOP and uc.reg_read(UC_X86_REG_ESP) == STACK + 4
        assert uc.mem_read(STACK + 4, 12) == b'\xa5' * 12
        assert all(uc.reg_read(reg) == 0x13570001 + i for i, reg in enumerate(SAVED))

    def check(name, *expected):
        assert uc.mem_read(BASE + DATA[name], 4 * len(expected)) == words(*expected), name

    # Empty groups, static prefix, duplicate registration and signed deltas.
    uc.mem_write(BASE + DATA['_smoothratio'], words(ratio))
    for fn in (2, 3, 4):
        call(fn)
    check('_numinterpolations', 0)
    locations = tuple(VALUES + 4 * i for i in range(len(old)))
    uc.mem_write(VALUES - 4, words(-11, 1, 2, 3, 4, -12))
    for ptr in (*locations, locations[1]):
        call(0, ptr)
    check('_numinterpolations', 4)
    check('_curipos', *locations)
    check('_oldipos', 1, 2, 3, 4)
    uc.mem_write(BASE + DATA['_startofdynamicinterpolations'], words(1))
    call(1, locations[0])
    check('_numinterpolations', 4)
    uc.mem_write(VALUES, words(*old))
    call(2)
    check('_oldipos', *old)
    uc.mem_write(VALUES, words(*live))
    call(3)
    check('_bakipos', *live)
    # SUB wraps before IMUL. SHRD keeps product bits 16..47, then ADD wraps again.
    result = [signed_word(a + ((signed_word(b - a) * ratio) >> 16)) for a, b in zip(old, live)]
    assert uc.mem_read(VALUES - 4, 24) == words(-11, *result, -12)
    call(4)
    assert uc.mem_read(VALUES - 4, 24) == words(-11, *live, -12)

    # Removing a middle entry must transfer the last entry in all three arrays.
    call(1, locations[1])
    call(1, locations[1])
    check('_numinterpolations', 3)
    for name, items in (('_curipos', locations), ('_oldipos', old), ('_bakipos', live)):
        check(name, items[0], items[3], items[2])
    uc.mem_write(BASE + DATA['_numinterpolations'], words(1024))
    call(0, 0)  # The capacity check must precede the pointer dereference.
    check('_numinterpolations', 1024)
    check('_startofdynamicinterpolations', 1)
    check('_smoothratio', ratio)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('simulation', type=Path)
    parser.add_argument('drawing', type=Path)
    args = parser.parse_args()
    low, high = -0x80000000, 0x7fffffff
    positions = (
        ((100, -30, -65, 8), (-9, 123, 88, 8)),
        ((high, low, high - 1, low + 1), (low, high, low + 1, high - 1)),
        # Adjacent equal deltas use the cached scale, including the most negative delta.
        ((0, high, 0, low), (low, -1, high, -1)),
    )
    for code in bodies(args.exe.read_bytes(), args.simulation.read_bytes(), args.drawing.read_bytes()):
        for ratio in (0, 1, 0x8000, 0xffff, 0x10000, 0x14000, -0x4000, low, high):
            for old, live in positions:
                exercise(code, ratio, old, live)
    print('PASS: five functions, 329 bytes, 30 LE pointers, 27 interpolation cases per image')
