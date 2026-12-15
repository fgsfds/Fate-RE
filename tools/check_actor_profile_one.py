"""Compare whole C actor behavior with the linked routine and validate each placement."""
import argparse
from collections import Counter
from pathlib import Path
from struct import pack_into

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

import actor_movement_fixture as fixture
from actor_profile_one import BASE, PUBLIC, COMPILED_SIZE, SIZE, placements
from actor_profile_one_sidestep import ADDRESS as SIDESTEP_ADDRESS, RAW_OFFSET as SIDESTEP_RAW_OFFSET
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


def check(executable, build):
    memory = image(executable)
    obj = (build/'act1m1.obj').read_bytes()
    code, refs = bind_leaf_details(obj, PUBLIC, DATA_OFFSETS, address=BASE, functions=FUNCTION_ADDRESSES)
    assert len(code) == COMPILED_SIZE and len(read_fixups(obj)) == 179
    pointers = read_le_fixups(executable)['pointers']
    original = memory[BASE:BASE+SIZE]
    all_data = Counter(v for p, v in pointers.items() if BASE <= p < BASE + SIZE)
    assert len(refs) == 156 and Counter(v+DS for v in refs.values()) == all_data
    candidate = bytearray(code)
    for site, target in refs.items():
        pack_into('<I', candidate, site, DS + target)

    def targets(block):
        md = Cs(CS_ARCH_X86, CS_MODE_32)
        return [int(ops, 0) for _, _, mnemonic, ops in md.disasm_lite(block, BASE) if mnemonic == 'call']

    assert len(targets(original)) == 23 and targets(original) == targets(candidate)
    nbytes = nsites = 0
    for symbol, address, size, _, _ in placements():
        part, fields = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=address,
                                         functions=FUNCTION_ADDRESSES)
        start = address + 0x25600
        assert part == executable[start:start+size], symbol
        verify_leaf_relocations(part, fields, pointers, address)
        nbytes += size
        nsites += len(fields)
    sidestep_obj = (build/'act1sid.obj').read_bytes()
    sidestep, sidestep_fields = bind_leaf_details(
        sidestep_obj, SIDESTEP_SYMBOL, DATA_OFFSETS, address=SIDESTEP_ADDRESS,
        functions=FUNCTION_ADDRESSES)
    assert sidestep == executable[SIDESTEP_RAW_OFFSET:SIDESTEP_RAW_OFFSET+SIDESTEP_SIZE]
    verify_leaf_relocations(sidestep, sidestep_fields, pointers, SIDESTEP_ADDRESS)
    assert not sidestep_fields
    nbytes += SIDESTEP_SIZE
    nsites += len(sidestep_fields)
    assert (nbytes, nsites) == (2032, 133)
    count = 0
    reference = fixture.execute(memory, original, BASE, cases)
    trial = fixture.execute(memory, bytes(candidate), BASE, cases)
    for left, right in zip(reference, trial, strict=True):
        assert left == right, (left, right)
        count += 1
    print(f'PASS: {count} complete actor cases per image, {nbytes} placed C bytes and {nsites} LE sites')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
