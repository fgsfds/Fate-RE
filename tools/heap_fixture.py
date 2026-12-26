"""Bind the complete small-model heap members, including their internal calls."""

from check_start_hook import DS, image
from heap_growth_unit import ENTRY, SIZE, LAYOUT
from le_fixups import read_le_fixups
from omf_fixups import read_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations


def heap_images(exe, obj):
    return _images(exe, obj, ENTRY, SIZE, LAYOUT, 33, 16)


def break_images(exe, obj):
    return _images(exe, obj, FUNCTION_ADDRESSES['sbrk_'], 385,
                   (('sbrk_', 0), ('__brk_', 191)), 12, 4)


def _images(exe, obj, base, size, layout, absolute, relative):
    original = image(exe)
    raw = base + 0x25600
    pointers = read_le_fixups(exe)['pointers']
    loaded = {name: DS + offset for name, offset in DATA_OFFSETS.items()}
    body = bytearray()
    sites = 0
    for symbol, offset in layout:
        address = base + offset
        if address != FUNCTION_ADDRESSES[symbol] or offset != len(body):
            raise ValueError('Unexpected heap entry ' + symbol)
        code, refs = bind_leaf_details(obj, symbol, DATA_OFFSETS, address=address,
                                       functions=FUNCTION_ADDRESSES)
        if code != exe[raw + offset:raw + offset + len(code)]:
            raise ValueError('Unloaded heap bytes differ for ' + symbol)
        verify_leaf_relocations(code, refs, pointers, address)
        bound, _ = bind_leaf_details(obj, symbol, loaded, address=address,
                                    functions=FUNCTION_ADDRESSES)
        body.extend(bound)
        sites += len(refs)
    fixes = read_fixups(obj)
    if (len(body) != size or sites != absolute or len(fixes) != absolute + relative
            or sum(f.relative for f in fixes) != relative):
        raise ValueError('Unexpected heap member size or OMF references')
    if body != original[base:base + size]:
        raise ValueError('Loaded heap bytes differ')
    restored = original[:base] + bytes(body) + original[base + size:]
    return original, restored
