"""Compare whole C actor behavior with the linked routine and validate each placement."""
import argparse
from collections import Counter
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

import actor_movement_fixture as fixture
from actor_profile_one import BASE, CONTEXTS, PUBLIC, SIZE, placements
from actor_profile_one_sidestep import ADDRESS as SIDESTEP_ADDRESS
from actor_profile_one_sidestep import SIZE as SIDESTEP_SIZE, SYMBOL as SIDESTEP_SYMBOL
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from omf_fixups import read_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations


def cases():
    yield dict(kind=3)
    for kind in (0, 1, 4):
        yield dict(tile=64, kind=kind)
    for kind in (4, 5):
        for defer, roll in ((1, 0), (0, 1), (0, 3)):
            yield dict(kind=kind, defer=defer, rolls=(roll, 3))
    for tile in (69, 70):
        for age in (60, 61, 200, 201):
            yield dict(tile=tile, age=age)
        yield dict(tile=tile, force=1)
        for horizon in (79, 84, 99, 101, 116, 121):
            yield dict(tile=tile, horizon=horizon, age=180)
    for tile in (59, 60, 61, 63, 65, 66, 67, 68):
        for age in (10, 11, 20, 21):
            yield dict(tile=tile, age=age)
    for dest, rise, tag in ((-1, 0, 0), (2, 0, 0), (4, 3071, 0),
                            (4, 3072, 0), (4, -1, 0x8000)):
        for action in (0, 1, 2):
            yield dict(tile=55 if action else 65, action=action, dest=dest, rise=rise, tag=tag)
    for action in (1, 2):
        for age in (49, 50):
            yield dict(action=action, age=age)
    for distance in (285, 286, 384, 385, 400, 401, 600, 601, 849, 850):
        for roll in (0, 1, 15, 16):
            yield dict(distance=distance, advance=1, rolls=(roll, 16))
    for delta_z in (4999, 5000):
        for strike in (15, 16, 30, 31):
            for roll in (0, 1):
                yield dict(distance=285, advance=1, delta_z=delta_z, rolls=(63, strike, roll, 7))
    for angle in (59, 60, 1024, 1987, 1988, 2047):
        for timer in (-1, 0):
            yield dict(distance=280, advance=1, angle=angle, timer=timer, rolls=(31, 31))


def instructions(code):
    return list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, BASE))


def targets(code):
    return [int(op, 0) for _, _, name, op in instructions(code) if name == 'call']


def trace(memory, code):
    visited = set()
    results = list(fixture.execute(memory, code, BASE, cases,
                                   coverage=visited, ordered_stores=True))
    # Frame 67 advances to 68. The jump taken if it exceeded 68 is unreachable.
    missed = [(pc, name) for pc, _, name, _ in instructions(code) if pc not in visited]
    assert [name for _, name in missed] == ['jmp'], missed
    return results


def check(executable, build):
    memory = image(executable)
    original = memory[BASE:BASE+SIZE]
    expected = trace(memory, original)
    assert len(expected) == 151 and len(targets(original)) == 23
    pointers = read_le_fixups(executable)['pointers']
    required = dict(pointers.between(BASE, BASE + SIZE))
    assert len(required) == 156
    loaded_data = {symbol: DS + offset for symbol, offset in DATA_OFFSETS.items()}
    objects = {}
    boundaries = {}
    for public, (name, size, _, _) in CONTEXTS.items():
        obj = objects[public] = (build/(name + '.obj')).read_bytes()
        code, refs = bind_leaf_details(obj, public, loaded_data, address=BASE,
                                       functions=FUNCTION_ADDRESSES)
        assert len(code) == size and len(read_fixups(obj)) == len(refs) + 23, name
        if public == PUBLIC:
            assert Counter(refs.values()) == Counter(required.values())
        assert targets(code) == targets(original), name
        assert trace(memory, code) == expected, name
        boundaries[public] = {pc - BASE for pc, *_ in instructions(code)} | {size}

    # The full builds may load a variable a different number of times.
    # Require exact DATA sites and targets on the integrated instruction stream.
    objects[SIDESTEP_SYMBOL] = (build/'act1sid.obj').read_bytes()
    parts = list(placements()) + [
        (SIDESTEP_SYMBOL, SIDESTEP_ADDRESS, SIDESTEP_SIZE, SIDESTEP_SYMBOL, 0)]
    combined = bytearray()
    sites = {}
    for symbol, address, size, public, offset in sorted(parts, key=lambda row: row[1]):
        assert address == BASE + len(combined), symbol
        if public in boundaries:
            assert {offset, offset + size} <= boundaries[public], symbol
        part, fields = bind_leaf_details(objects[public], symbol, DATA_OFFSETS,
                                         address=address, functions=FUNCTION_ADDRESSES)
        start = address + 0x25600
        assert part == executable[start:start+size], symbol
        verify_leaf_relocations(part, fields, pointers, address)
        sites.update({address + site: DS + value for site, value in fields.items()})
        loaded, _ = bind_leaf_details(objects[public], symbol, loaded_data,
                                      address=address, functions=FUNCTION_ADDRESSES)
        assert sum(n for _, n, _, _ in instructions(loaded)) == size, symbol
        combined.extend(loaded)
    assert sites == required and combined == original
    assert trace(memory, bytes(combined)) == expected
    print(f'PASS: {len(expected)} cases per image across {len(CONTEXTS)} complete builds '
          f'and integrated C, {len(combined)} bytes, {len(sites)} LE sites and 23 calls')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
