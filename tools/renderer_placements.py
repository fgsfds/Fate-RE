"""Check the selected instructions of fully exercised renderer passes."""
from collections import Counter
from dataclasses import replace
from struct import unpack_from

from restoration_build import Unit
from verify_c_leaf import (DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details,
                           read_le_fixups, verify_leaf_relocations)


def compare_loaded(original, address, source, pc, offset, calls, *, shared_exit=None):
    """Prove both targets of each relocated call or declared terminal jump."""
    end = offset + len(original)
    cursor = 0
    for field, target in sorted(calls.items()):
        if field + 4 <= offset or field >= end:
            continue
        pos = field - offset
        assert cursor < pos and field + 4 <= end
        if source[field - 1] == 0xe9:
            assert shared_exit is not None and target == shared_exit
            assert field + 4 == end == len(source)
        else:
            assert source[field - 1] == 0xe8
        assert source[offset + cursor:field] == original[cursor:pos]
        assert pc + field + 4 + unpack_from('<i', source, field)[0] == target
        assert address + pos + 4 + unpack_from('<i', original, pos)[0] == target
        cursor = pos + 4
    assert source[offset + cursor:end] == original[cursor:]


def check_passes(executable, build, module, layout, exercise, *, references, calls, totals,
                 switch_check=None, shared_exit=None):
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
            if shared_exit is not None:
                assert not prefix and code[-5] == 0xe9 and targets[len(code)-4] == shared_exit
            if prefix:
                edges = exercise(base, code, unit)
                switch_check(base, code, local, edges)
                assert all(i >= prefix for i in targets)
                targets = {i - prefix: target for i, target in targets.items()}
            else:
                assert not local
                edges = exercise(base, code, unit) if shared_exit is not None else exercise(base, code)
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
                if shared_exit is not None and offset + n == len(code):
                    assert lo + n == len(loaded)
                compare_loaded(loaded[lo:lo + n], address, code, pc, offset, targets,
                               shared_exit=shared_exit)
            verify_leaf_relocations(part, refs, pointers, address)
            assert occupied.isdisjoint(range(lo, lo + n))
            occupied.update(range(lo, lo + n))
            fields += len(refs)
            count += 1
    assert (count, len(occupied), fields) == totals
    print(f'PASS: {count} placements, {len(occupied)} new instruction bytes, {fields} LE fields')
