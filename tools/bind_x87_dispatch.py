"""Bind Watcom's near function-pointer tables to the recovered x87 CODE layout."""
from functools import lru_cache
import struct

# Label, OMF offset, image address and extent of each near pointer array.
DISPATCH_TABLES = (
    ('address', 0, 0x67afc, 192),
    ('memory', 192, 0x67bbc, 256),
    ('register', 448, 0x67cbc, 256),
    ('sign_test', 704, 0x68ad0, 32),
    ('constant', 736, 0x68b51, 32),
    ('d9_stack', 768, 0x68d6c, 32),
    ('d9_math', 800, 0x68e76, 32),
    ('fnop', 832, 0x68991, 32),
    ('fucompp', 864, 0x68f8e, 32),
    ('fpu_control', 896, 0x69017, 32),
    ('fcompp', 928, 0x69220, 32),
    ('fnstsw', 960, 0x693d5, 32),
)
DISPATCH_SIZE = sum(size for _, _, _, size in DISPATCH_TABLES)


@lru_cache(maxsize=1)
def target_addresses():
    # Reuse the production placement registry for each named handler.
    from verify_c_leaf import LEAVES
    from verify_assembly_suite import ROUTINES, SPLIT_ENTRY_POINTS
    candidates = {}
    for name, (raw, _) in LEAVES.items():
        # Whole C handlers may already export the table's exact external.
        entry = name.removeprefix('x87_target_').rstrip('_')
        candidates.setdefault(entry, set()).add(raw - 0x25600)
    for name, _, _, address, _, _ in ROUTINES:
        candidates.setdefault(name.rstrip('_'), set()).add(address)
    for name, address in SPLIT_ENTRY_POINTS.items():
        candidates.setdefault(name.rstrip('_'), set()).add(address)
    return {name: next(iter(addresses)) for name, addresses in candidates.items()
            if len(addresses) == 1}


def bind_x87_dispatch(blob):
    from verify_c_leaf import parsed_leaf_object
    segments, publics, externals, groups, fixups = parsed_leaf_object(blob)
    layout = tuple((6, start, f'_x87_{name}_dispatch') for name, start, _, _ in DISPATCH_TABLES)
    if publics != layout:
        raise ValueError('Unexpected x87 dispatch public layout')
    if (segments[6]['cls'].upper() != 'CODE' or len(segments[6]['data']) != DISPATCH_SIZE
            or any(s and s['data'] for i, s in enumerate(segments) if i != 6)):
        raise ValueError('Unexpected x87 dispatch segments')
    if len(fixups) != DISPATCH_SIZE // 4:
        raise ValueError('Incomplete x87 dispatch fixups')
    code = bytearray(segments[6]['data'])
    addresses = target_addresses()
    bindings = {}
    for index, fix in enumerate(fixups):
        offset = index * 4
        if (fix.segment != 6 or fix.offset != offset or fix.location != 9 or fix.width != 4
                or fix.relative or fix.frame[0] != 1 or fix.frame[1] not in groups
                or fix.target[0] != 2 or not 0 < fix.target[1] < len(externals)
                or fix.displacement or code[offset:offset+4] != bytes(4)):
            raise ValueError('Unexpected x87 dispatch relocation form')
        symbol = externals[fix.target[1]]
        if not symbol or not symbol.startswith('x87_target_') or not symbol.endswith('_'):
            raise ValueError('Unexpected x87 dispatch target')
        name = symbol[len('x87_target_'):-1]
        if name not in addresses:
            raise ValueError('Unresolved or ambiguous x87 handler: '+name)
        target = addresses[name]
        bindings[offset] = target - 0x10000
        struct.pack_into('<I', code, offset, bindings[offset])
    return bytes(code), bindings


def verify_dispatch_tables(blob, exe, pointers):
    """Verify every array in the shared CODE object for full and focused checks."""
    from verify_c_leaf import verify_leaf_relocations
    code, targets = bind_x87_dispatch(blob)
    tables = []
    for label, start, address, size in DISPATCH_TABLES:
        table = code[start:start+size]
        raw = address + 0x25600
        if len(table) != size or table != exe[raw:raw+size]:
            raise ValueError('x87 dispatch differs: ' + label)
        bindings = {site - start: target for site, target in targets.items()
                    if start <= site < start + size}
        verify_leaf_relocations(table, bindings, pointers, address, code_bindings=bindings)
        tables.append((start, address, table, len(bindings)))
    return tables
