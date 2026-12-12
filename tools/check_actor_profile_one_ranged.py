"""Exercise the dual firing strips, sector hints and movement with modeled Build calls."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import groupby
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

from actor_profile_one_ranged import ENTRY, LENGTH, PUBLICS, placements
from check_actor_profile_two_mode_two import (BIAS, DATA_BASE, RETURN_PINS, TARGET_ACTOR,
                                              branches, run)
from le_fixups import read_le_fixups
from omf_fixups import read_fixups
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, TARGET_SHA256, bind_leaf_details,
                           verify_leaf_relocations)


def cases():
    yield dict(kind=3, slot=-1)
    for kind in (3, 4, 5):
        yield dict(kind=kind, target_actor=TARGET_ACTOR)
        yield dict(kind=kind, base_tile=32750)
    for other in (0, TARGET_ACTOR):
        for clock in (0, 1):
            for tile in (159, 160, 165, 166, 170, 171, 179, 180, 185, 186, 190, 191):
                yield dict(tile=tile, clock=clock, target_actor=other)
        for tile in (155, 175):
            for shot in (79, 80, 255):
                for visible in (0, 1, 0xf0010001):
                    yield dict(tile=tile, random=[6, shot, 512, 0], target_actor=other,
                               visible=visible)
            yield dict(tile=tile, fired=1, random=[7, 17, 0, 0, 512, 0], target_actor=other)
        yield dict(tile=155, shot_tile=175, random=[7, 1, 1], target_actor=other)
        for kind in (0, 1, 2, 6):
            for move in (0, 1, 4, 5):
                for roll in (127, 128):
                    yield dict(kind=kind, move_kind=move, target_actor=other, random=[roll])
        for floor_hit in (0xbfff, 0xc000, 0xc005, 0xffffffff):
            yield dict(kind=1, floor_hit=floor_hit, target_actor=other, random=[32767, 0])
        for kind in (0, 1, 2):
            for recovery in (0, 1):
                yield dict(kind=kind, destination_sector=-1, visible=0, recovery=recovery,
                           target_actor=other, candidates=[()])
        yield dict(kind=2, tile=175, recovery=0, target_actor=other)
        yield dict(kind=2, tile=175, recovery=1, target_actor=other)
    # A rejected attempt supplies the next lookup's starting sector.
    for hitag in (None, 1, 2):
        for first in ((), (1,), (2,)):
            yield dict(kind=2, hitag=hitag, candidates=[first, (1, 2)], visibility=[0, 0, 1],
                       seed=-1, random=[512, 0, 0, 1024])
    for seed in (1, 2, -1):
        yield dict(kind=2, seed=seed, visibility=[0, 1], candidates=[(1, 2)],
                   random=[512, 0])


def observations(result):
    # The alternate units can schedule independent ordinary loads differently.
    # Keep addresses, sizes, values and multiplicity. Every write or callback
    # ends a read group, so no observation can move past a side effect.
    trace = []
    for reads, events in groupby(result['trace'], lambda e: e[0] == 'read'):
        trace.extend(sorted(events) if reads else events)
    return result['result'], trace


def check(exe, build):
    if not __debug__:
        raise RuntimeError("Assertions must remain enabled")
    assert sha256(exe).hexdigest() == TARGET_SHA256
    original = exe[ENTRY + BIAS:ENTRY + BIAS + LENGTH]
    for ret, cleanup in RETURN_PINS.values():
        instruction = bytes((0xc2, cleanup, 0)) if cleanup else bytes((0xc3,))
        assert exe[ret + BIAS:ret + BIAS + len(instruction)] == instruction
    pointers = read_le_fixups(exe)['pointers']
    fields = dict(pointers.between(ENTRY, ENTRY + LENGTH))
    assert len(fields) == 89
    md = Cs(CS_ARCH_X86, CS_MODE_32)

    def calls(code):
        return [int(o, 0) for _, _, m, o in md.disasm_lite(code, ENTRY) if m == 'call']

    assert len(calls(original)) == 14
    objects = {unit: (build / (unit + '.obj')).read_bytes() for unit in PUBLICS}
    blocks = []
    boundaries = {}
    for unit, (symbol, size, _) in PUBLICS.items():
        blob = objects[unit]
        code, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=ENTRY,
                                       functions=FUNCTION_ADDRESSES)
        assert len(code) == size and len(read_fixups(blob)) == 103
        assert calls(code) == calls(original)
        mapping = {ENTRY + k: DATA_BASE + v for k, v in refs.items()}
        assert Counter(mapping.values()) == Counter(fields.values())
        blocks.append((unit, code, mapping))
        boundaries[unit] = {a for a, *_ in md.disasm_lite(code, 0)} | {len(code)}
    original_boundaries = {a for a, *_ in md.disasm_lite(original, 0)} | {len(original)}
    placed, sites = bytearray(), {}
    for symbol, unit, start, offset, length in placements():
        assert {start, start + length} <= original_boundaries
        assert {offset, offset + length} <= boundaries[unit]
        assert len(placed) == start
        address = ENTRY + start
        part, refs = bind_leaf_details(objects[unit], symbol, DATA_OFFSETS, address=address,
                                       functions=FUNCTION_ADDRESSES)
        assert part == original[start:start+length], symbol
        verify_leaf_relocations(part, refs, pointers, address)
        sites.update({address + k: DATA_BASE + v for k, v in refs.items()})
        placed.extend(part)
    assert placed == original and sites == fields
    blocks.insert(0, ('placed', bytes(placed), sites))
    blocks.insert(0, ('reference', original, fields))
    expected = []
    for name, code, mapping in blocks:
        jumps = branches(code, ENTRY)
        reached = set()
        for i, case in enumerate(cases()):
            result, edges = run(case, code, mapping, jumps, False, entry=ENTRY, dual=True)
            reached.update(a for a, _ in edges)
            if name == 'reference':
                expected.append(result)
            elif name == 'placed':
                assert result == expected[i], (name, case)
            else:
                assert observations(result) == observations(expected[i]), (name, case)
        assert reached == jumps.keys(), (name, jumps.keys() - reached)
    assert [r['result']['sector'] for r in expected[-3:]] == [1, 2, 2]
    print(f'PASS: {len(expected)} cases per image, all branch sites, {LENGTH} placed bytes, '
          f'{len(fields)} LE references and 14 calls. Real callback cleanup, engine calls modeled.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.build)
