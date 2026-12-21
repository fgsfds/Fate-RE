"""Bind Watcom's near function-pointer tables to the recovered x87 CODE layout."""
from functools import lru_cache
import struct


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
    if publics != ((6, 0, '_x87_address_dispatch'), (6, 192, '_x87_memory_dispatch'),
                   (6, 448, '_x87_register_dispatch')):
        raise ValueError('Unexpected x87 dispatch public layout')
    if (segments[6]['cls'].upper() != 'CODE' or len(segments[6]['data']) != 704
            or any(s and s['data'] for i, s in enumerate(segments) if i != 6)):
        raise ValueError('Unexpected x87 dispatch segments')
    if len(fixups) != 176:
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
