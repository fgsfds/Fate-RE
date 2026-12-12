"""Check single-function Watcom objects with external DATA references and near calls."""
from collections import Counter
from struct import unpack_from

from check_start_hook import image
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, parsed_leaf_object, verify_leaf_relocations


def verify_standalone(executable, obj, symbol, entry, size, *, offsets, counts, functions, calls, private):
    """Return the original, normally loaded and independently relocated bodies with their addresses."""
    if not __debug__:
        raise RuntimeError('Assertions must remain enabled')
    _, publics, names, groups, fixups = parsed_leaf_object(obj)
    assert publics == ((1, 0, symbol),)
    assert all(f.segment == 1 and (f.location, f.width) == (9, 4)
               and f.frame[0] == 1 and f.frame[1] in groups and not f.displacement
               and f.target[0] == 2 and 0 < f.target[1] < len(names) for f in fixups)
    assert set(offsets) == set(counts) and set(functions) == set(calls)
    assert Counter(names[f.target[1]] for f in fixups if not f.relative) == counts
    assert [names[f.target[1]] for f in fixups if f.relative] == calls
    code, refs = bind_leaf_details(obj, symbol, offsets, address=entry, functions=functions)
    raw = entry + 0x25600
    assert len(refs) == sum(counts.values()) and len(code) == size and code == executable[raw:raw + size]
    verify_leaf_relocations(code, refs, read_le_fixups(executable)['pointers'], entry)

    loaded = {name: 0x80000 + offset for name, offset in offsets.items()}
    linked, _ = bind_leaf_details(obj, symbol, loaded, address=entry, functions=functions)
    original = bytes(image(executable)[entry:entry + size])
    assert linked == original
    relocated, _ = bind_leaf_details(obj, symbol, loaded, address=private, functions=functions)
    assert abs(private - entry) >= size and len(relocated) == size
    for fix in fixups:
        site = fix.offset
        if fix.relative:
            assert site > 0 and relocated[site - 1] == 0xe8
            target = private + site + 4 + unpack_from('<i', relocated, site)[0]
            assert target == functions[names[fix.target[1]]]
        else:
            assert relocated[site:site + 4] == linked[site:site + 4]
    return (original, entry), (linked, entry), (relocated, private)
