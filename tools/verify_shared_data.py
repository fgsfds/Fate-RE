"""Check symbolic OMF consumers of a shared initialized DATA block."""
from verify_c_leaf import DATA_OFFSETS, parsed_leaf_object


def check_bindings(unit, blob, ds, size, publics, expected):
    segments, _, names, groups, fixups = parsed_leaf_object(blob)
    publics = dict(publics)
    actual = []
    for fix in fixups:
        if fix.target[0] != 2:
            continue
        if not 0 < fix.target[1] < len(names):
            raise ValueError('Invalid external index')
        name = names[fix.target[1]]
        if name not in publics:
            if ds <= DATA_OFFSETS.get(name, -1) < ds + size:
                raise ValueError(f'Unexpected {unit} DATA alias {name}')
            continue
        seg = segments[fix.segment]
        if (seg['cls'] != 'CODE' or fix.relative or (fix.location, fix.width) != (9, 4)
                or fix.frame[0] != 1 or fix.frame[1] not in groups or fix.displacement):
            raise ValueError(f'Invalid {unit} DATA fixup for {name}')
        addend = seg['data'][fix.offset:fix.offset + 4]
        if len(addend) != 4:
            raise ValueError('Partial DATA operand')
        actual.append((name, int.from_bytes(addend, 'little')))
    if actual != expected:
        raise ValueError(f'Unexpected {unit} shared DATA bindings')
