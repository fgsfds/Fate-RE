"""Check the complete movement code and the exact profile-two placements."""
import argparse
from collections import Counter
from pathlib import Path
from struct import pack_into

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

from actor_movement_fixture import ACTOR, data, execute
from actor_profile_two_movement import ENTRY, LENGTH, PUBLICS, placements
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from omf_fixups import read_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations


def cases():
    yield dict(kind=3)
    for kind in (0, 1, 4, 5):
        yield dict(tile=59, kind=kind)
    for kind in (4, 5):
        for defer, roll in ((1, 0), (0, 0), (0, 2), (0, 3), (0, 7)):
            yield dict(kind=kind, defer=defer, rolls=(roll, 3))
    for tile in (44, 45, 46, 53, 54, 55, 56, 57, 58, 60, 61, 62, 63, 64):
        for age in (-1, 10, 11, 20, 21, 50, 51):
            yield dict(tile=tile, age=age)
    for dest, rise, tag in ((-1, 0, 0), (2, 0, 0), (4, 3071, 0),
                            (4, 3072, 0), (4, -1, 0x8000)):
        for action in (0, 1, 2, 3):
            yield dict(tile=50 if action else 60, action=action, dest=dest, rise=rise, tag=tag)
    for action in (-1, 1, 2):
        for age in (49, 50):
            yield dict(action=action, age=age)
    for distance in (285, 286, 384, 385, 400, 401, 600, 601, 849, 850):
        for roll in (0, 1, 15, 16, 63):
            yield dict(distance=distance, advance=1, rolls=(roll, 16))
    for delta_z in (-5000, -4999, 4999, 5000):
        for strike in (15, 16, 30, 31):
            for roll in (0, 1):
                yield dict(distance=285, advance=1, delta_z=delta_z, rolls=(63, strike, roll, 7))
    for distance in (0, 285, 600, 601, 851):
        for counter in (-200, 0, 200, 849 - distance, 850 - distance):
            yield dict(distance=distance, counter=counter)
    for ticks in (0, 1, 17):
        for action in (0, 1, 2):
            yield dict(tile=50 if action else 62, age=11, ticks=ticks, action=action,
                       px=-0x7ffffffe, py=0x7fffffff)


def instructions(code):
    return list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, ENTRY))


def targets(code):
    return [int(op, 0) for _, _, m, op in instructions(code) if m == 'call']


def trace(memory, code):
    visited = set()
    result = list(execute(memory, code, ENTRY, cases, profile='profile_two', idle=50,
                          coverage=visited, ordered_stores=True))
    # Advancing frame 61 always yields 62. Its jump for a value above 62
    # is unreachable. Exercise every other instruction in every build.
    missed = [(pc, m) for pc, _, m, _ in instructions(code) if pc not in visited]
    assert [m for _, m in missed] == ['jmp'], missed
    return result


def check(executable, build):
    memory = image(executable)
    original = executable[ENTRY + 0x25600:ENTRY + 0x25600 + LENGTH]
    expected = trace(memory, memory[ENTRY:ENTRY + LENGTH])
    assert len(expected) == 255
    fields = read_le_fixups(executable)['pointers']
    required = dict(fields.between(ENTRY, ENTRY + LENGTH))
    assert len(required) == 132 and len(targets(original)) == 21
    # Exercise each private array. Initializing the other profile's fields
    # can otherwise leave a large part of the timing logic untested.
    touched = set().union(*(set(dirty) for _, _, dirty in expected))
    for name, stride in [('action', 2), ('last_frame_clock', 4), ('frame_counter', 4)]:
        assert data('profile_two_' + name) + ACTOR * stride in touched
        assert data('actor_' + name) + ACTOR * stride not in touched

    objects = {unit: (build / (unit + '.obj')).read_bytes() for unit in PUBLICS}
    for unit, (public, size, _) in PUBLICS.items():
        obj = objects[unit]
        code, refs = bind_leaf_details(obj, public, DATA_OFFSETS, address=ENTRY,
                                       functions=FUNCTION_ADDRESSES)
        assert len(code) == size and len(read_fixups(obj)) == 153
        assert Counter(DS + v for v in refs.values()) == Counter(required.values())
        assert targets(code) == targets(original)
        candidate = bytearray(code)
        for site, target in refs.items():
            pack_into('<I', candidate, site, DS + target)
        for left, right in zip(expected, trace(memory, bytes(candidate)), strict=True):
            assert left == right, (unit, left, right)

    placed, actual = bytearray(), {}
    for symbol, unit, start, offset, size in placements():
        assert start == len(placed)
        address = ENTRY + start
        part, refs = bind_leaf_details(objects[unit], symbol, DATA_OFFSETS, address=address,
                                       functions=FUNCTION_ADDRESSES)
        assert part == original[start:start + size], symbol
        verify_leaf_relocations(part, refs, fields, address)
        actual.update({address + k: DS + v for k, v in refs.items()})
        placed.extend(part)
    assert placed == original and actual == required
    print(f'PASS: {len(expected)} cases per image, all conditional sites, ordered stores and '
          f'calls, {len(placed)} C bytes, {len(actual)} LE references and 21 calls. Engine calls modeled.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
