"""Exercise the complete grownear object, including its internal calls."""

from check_start_hook import DS, image
from heap_growth_unit import ENTRY, RAW, SIZE, LAYOUT
from le_fixups import read_le_fixups
from omf_fixups import read_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations


def heap_images(exe, obj):
    original = image(exe)
    pointers = read_le_fixups(exe)['pointers']
    loaded = {name: DS + offset for name, offset in DATA_OFFSETS.items()}
    body = bytearray()
    sites = 0
    for symbol, offset in LAYOUT:
        address = ENTRY + offset
        if address != FUNCTION_ADDRESSES[symbol] or offset != len(body):
            raise ValueError('Unexpected heap entry ' + symbol)
        code, refs = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=address,
                                       functions=FUNCTION_ADDRESSES)
        if code != exe[RAW + offset:RAW + offset + len(code)]:
            raise ValueError('Unloaded heap bytes differ for ' + symbol)
        verify_leaf_relocations(code, refs, pointers, address)
        bound, _ = bind_leaf_details(obj, symbol, loaded, address=address,
                                    functions=FUNCTION_ADDRESSES)
        body.extend(bound)
        sites += len(refs)
    fixes = read_fixups(obj)
    if len(body) != SIZE or sites != 33 or len(fixes) != 49 or sum(f.relative for f in fixes) != 16:
        raise ValueError('Unexpected grownear size or OMF references')
    if body != original[ENTRY:ENTRY + SIZE]:
        raise ValueError('Loaded heap bytes differ')
    restored = original[:ENTRY] + bytes(body) + original[ENTRY + SIZE:]
    return original, restored
