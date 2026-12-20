"""Bind complete pairs of Build plane scans and wall projections."""
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, parsed_leaf_object,
    verify_leaf_relocations,
)

PLANES = (('ceilscan_', 0x478b5, 1623, 150), ('florscan_', 0x47f0c, 1658, 151))
WALLS = (('owallmost_', 0x5e350, 1236, 45), ('wallmost_', 0x5e824, 2516, 107))


def plane_images(exe, obj, start, size):
    return pair_images(exe, obj, start, size, PLANES, 19)


def wall_images(exe, obj, start, size):
    return pair_images(exe, obj, start, size, WALLS, 1)


def pair_images(exe, obj, start, size, entries, calls):
    original = image(exe)
    restored = bytearray(original)
    segments, publics, _, _, fixups = parsed_leaf_object(obj)
    expected = [(1, entry - entries[0][1], name) for name, entry, _, _ in entries]
    length = sum(n for _, _, n, _ in entries)
    data = sum(n for _, _, _, n in entries)
    if (sorted(publics) != expected or len(segments[1]['data']) != length
            or len(fixups) != data + calls or sum(f.relative for f in fixups) != calls):
        raise ValueError(f'Expected {length} bytes with {data} DATA references and {calls} calls')
    pointers = read_le_fixups(exe)['pointers']
    loaded = {name: offset + DS for name, offset in DATA_OFFSETS.items()}
    sites = set()
    for name, entry, length, count in entries:
        raw = entry + 0x25600
        code, refs = bind_leaf_details(obj, name, DATA_OFFSETS, address=entry, functions=FUNCTION_ADDRESSES)
        if (LEAVES[name] != (raw, length) or len(code) != length or len(refs) != count
                or code != exe[raw:raw+length]):
            raise ValueError(f'{name} or its references differ')
        verify_leaf_relocations(code, refs, pointers, entry)
        sites.update(entry + offset for offset in refs)
        bound, _ = bind_leaf_details(obj, name, loaded, address=entry, functions=FUNCTION_ADDRESSES)
        if bound != original[entry:entry+length]:
            raise ValueError(f'{name} loaded image differs')
        restored[entry:entry+length] = bound

    stop = start + size
    if not any(entry <= start < stop <= entry + n for _, entry, n, _ in entries):
        raise ValueError('Fixture outside a complete function')
    if any(pos < start < pos+4 or pos < stop < pos+4 for pos in sites):
        raise ValueError('Fixture splits a DATA reference')
    return (('original', original), ('restored', bytes(restored))), sum(start <= pos < stop for pos in sites)
