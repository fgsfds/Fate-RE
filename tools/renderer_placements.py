"""Check the selected instructions of fully exercised renderer passes."""
from collections import Counter
from dataclasses import replace
from struct import unpack_from

from restoration_build import Unit
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details,
                           read_le_fixups, verify_leaf_relocations)


def compare_loaded(original, address, source, pc, offset, calls):
    """Match every loaded byte except relocated call fields, then prove both targets."""
    end = offset + len(original)
    cursor = 0
    for field, target in sorted(calls.items()):
        if not offset <= field < end:
            continue
        pos = field - offset
        assert cursor < pos and field + 4 <= end
        assert source[field - 1] == 0xe8
        assert source[offset + cursor:field] == original[cursor:pos]
        assert pc + field + 4 + unpack_from('<i', source, field)[0] == target
        assert address + pos + 4 + unpack_from('<i', original, pos)[0] == target
        cursor = pos + 4
    assert source[offset + cursor:end] == original[cursor:]


def check_passes(executable, build, module, layout, exercise, *, references, calls, totals, switch_check=None):
    from check_start_hook import image
    entry = layout.ENTRY
    prefix = module.prefix
    assert module.raw + prefix == entry + 0x25600 and module.instructions == layout.LENGTH
    assert bool(prefix) == bool(switch_check)
    target = executable[module.raw + prefix:module.end]
    full = image(executable)[entry - prefix:entry + layout.LENGTH]
    cuts = exercise(entry - prefix, full)
    loaded = full[prefix:]
    pointers = read_le_fixups(executable)['pointers']
    fields, count, occupied = 0, 0, set()
    assert references.keys() == layout.PUBLICS.keys()
    for unit, (public, size, _) in layout.PUBLICS.items():
        blob = (build / (unit + '.obj')).read_bytes()
        context = replace(module, unit=Unit(module.unit.source, unit), symbol=public, instructions=size)
        # An uncut pass may extend into the next routine at its original address.
        trials = []
        for base in (0x330000, 0x340000):
            code, data, local, targets = context.bind(blob, base=base, loaded=True)
            assert len(data) == references[unit]
            assert Counter(targets.values()) == calls
            if prefix:
                edges = exercise(base, code, unit)
                switch_check(base, code, local, edges)
                assert all(i >= prefix for i in targets)
                targets = {i - prefix: target for i, target in targets.items()}
            else:
                assert not local
                edges = exercise(base, code)
            trials.append((base + prefix, code[prefix:], edges, targets))
        for symbol, owner, lo, offset, n in layout.placements():
            if unit != owner:
                continue
            address = entry + lo
            part, refs = bind_leaf_details(blob, symbol, DATA_OFFSETS, address=address,
                                           functions=FUNCTION_ADDRESSES)
            assert {lo, lo + n} <= cuts and part == target[lo:lo + n], symbol
            for pc, code, edges, targets in trials:
                assert {offset, offset + n} <= edges, symbol
                compare_loaded(loaded[lo:lo + n], address, code, pc, offset, targets)
            verify_leaf_relocations(part, refs, pointers, address)
            assert occupied.isdisjoint(range(lo, lo + n))
            occupied.update(range(lo, lo + n))
            fields += len(refs)
            count += 1
    assert (count, len(occupied), fields) == totals
    print(f'PASS: {count} placements, {len(occupied)} new instruction bytes, {fields} LE fields')
