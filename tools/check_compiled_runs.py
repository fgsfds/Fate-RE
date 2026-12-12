"""Verify complete compiler contexts and the exact instructions placed from them."""
from collections import Counter
from struct import pack_into

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

from check_runtime_copy_interiors import mutate_code, mutate_external
from check_start_hook import DS
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations


def instructions(code, entry):
    items = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm_lite(code, entry))
    assert sum(item[1] for item in items) == len(code)
    return items


def targets(code, entry):
    return [int(op, 0) for _, _, m, op in instructions(code, entry) if m == 'call']


def check_runs(executable, memory, build, layout, counts, extra_load=None):
    """Check instruction, reference and call counts, then bind the final layout.

    A complete object can reload one specific global up to twice more than
    the original. Only callers with evidence for that reload pass extra_load.
    Placed references must always match the entire LE site and target map.
    """
    entry, length = layout.ENTRY, layout.LENGTH
    original = executable[entry + 0x25600:entry + 0x25600 + length]
    candidates = {}
    fields = read_le_fixups(executable)['pointers']
    required = dict(fields.between(entry, entry + length))
    assert (len(instructions(original, entry)), len(required), len(targets(original, entry))) == counts
    objects = {unit: (build / (unit + '.obj')).read_bytes() for unit in layout.PUBLICS}
    boundaries = {}
    for unit, (public, size, _) in layout.PUBLICS.items():
        pointers = {}
        code, refs = bind_leaf_details(objects[unit], public, DATA_OFFSETS, address=entry,
                                       functions=FUNCTION_ADDRESSES, code_bindings=pointers)
        assert len(code) == size and targets(code, entry) == targets(original, entry)
        boundaries[unit] = {pc - entry for pc, *_ in instructions(code, entry)} | {size}
        more = len(refs) - len(required)
        assert 0 <= more <= (2 if extra_load is not None else 0)
        values = {site: (0x10000 if site in pointers else DS) + v for site, v in refs.items()}
        assert Counter(values.values()) == (
            Counter(required.values()) + Counter({extra_load: more}))
        candidate = bytearray(code)
        for site, target in values.items():
            pack_into('<I', candidate, site, target)
        candidates[unit] = bytes(candidate)

    expected_bounds = {pc - entry for pc, *_ in instructions(original, entry)} | {length}
    part_code = bytearray()
    bound = {}
    for symbol, unit, start, offset, size in layout.placements():
        assert start == len(part_code)
        assert start in expected_bounds and start + size in expected_bounds
        assert offset in boundaries[unit] and offset + size in boundaries[unit]
        address = entry + start
        pointers = {}
        part, refs = bind_leaf_details(objects[unit], symbol, DATA_OFFSETS, address=address,
                                       functions=FUNCTION_ADDRESSES, code_bindings=pointers)
        assert part == original[start:start + size], symbol
        verify_leaf_relocations(part, refs, fields, address, code_bindings=pointers)
        bound.update({address + k: (0x10000 if k in pointers else DS) + v for k, v in refs.items()})
        part_code.extend(part)
    assert part_code == original and bound == required
    placed = bytearray(memory)
    placed[entry:entry + length] = part_code
    for site, target in bound.items():
        pack_into('<I', placed, site, target)
    assert placed == memory
    return bytes(placed), candidates, objects


def reject_corruption(layout, objects, data_symbol, call_symbol, prefix=0):
    # Bind a placed run from each context. Both the private function and
    # its original OMF references must be pinned, even outside the run.
    runs = list(layout.placements())
    for unit, blob in objects.items():
        symbol, _, start, _, _ = next(r for r in runs if r[1] == unit)
        size = layout.PUBLICS[unit][1]
        mutations = [mutate_code(blob, prefix, 0xcb), mutate_code(blob, prefix + size - 1, 0xcb),
                     mutate_external(blob, *data_symbol), mutate_external(blob, *call_symbol)]
        if prefix:
            mutations.append(mutate_code(blob, 0, 0xcb))
        for altered in mutations:
            try:
                bind_leaf_details(altered, symbol, DATA_OFFSETS, address=layout.ENTRY + start,
                                  functions=FUNCTION_ADDRESSES)
            except ValueError as error:
                assert str(error) in ('Compiler private context digest differs',
                                      'Compiler context fixup records differ',
                                      'Compiler switch prefix differs'), str(error)
            else:
                raise AssertionError(f'Corrupt object accepted for {unit}')
