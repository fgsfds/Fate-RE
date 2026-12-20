"""Bind the complete plane scans, including their shared timer and epilogue."""
from check_start_hook import DS, image
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, parsed_leaf_object,
    verify_leaf_relocations,
)

PLANES = (('ceilscan_', 0x478b5, 1623, 150), ('florscan_', 0x47f0c, 1658, 151))


def plane_images(exe, obj, start, size):
    original = image(exe)
    restored = bytearray(original)
    segments, publics, _, _, fixups = parsed_leaf_object(obj)
    expected = [(1, entry - PLANES[0][1], name) for name, entry, _, _ in PLANES]
    if (sorted(publics) != expected or len(segments[1]['data']) != 3281
            or len(fixups) != 320 or sum(f.relative for f in fixups) != 19):
        raise ValueError('Expected two complete plane scans with 301 DATA references and 19 calls')
    pointers = read_le_fixups(exe)['pointers']
    loaded = {name: offset + DS for name, offset in DATA_OFFSETS.items()}
    sites = set()
    for name, entry, length, count in PLANES:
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
    if not any(entry <= start < stop <= entry + n for _, entry, n, _ in PLANES):
        raise ValueError('Fixture outside a plane function')
    if any(pos < start < pos+4 or pos < stop < pos+4 for pos in sites):
        raise ValueError('Fixture splits a DATA reference')
    return (('original', original), ('restored', bytes(restored))), sum(start <= pos < stop for pos in sites)
