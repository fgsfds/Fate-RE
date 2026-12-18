"""Resolve supported Watcom OMF DATA pointers into file-form offsets."""
import struct

from match_objects import read_object
from omf_fixups import read_externals, read_fixups


def bind_initialized_data(blob, public, size, symbols):
    """Bind 32-bit group-relative external pointers using supplied offsets.

    Symbols map OMF names to file-form offsets in the DATA or CODE object.
    The returned relocation map identifies the resolved offsets by site.
    """
    segments, publics = read_object(blob)
    populated = [(i, s) for i, s in enumerate(segments) if s and s['data']]
    if (len(populated) != 1 or populated[0][1]['cls'] != 'DATA'
            or len(populated[0][1]['data']) != size
            or publics != [(populated[0][0], 0, public)]):
        raise ValueError('Unexpected initialized DATA layout')
    segment, data = populated[0]
    payload = bytearray(data['data'])
    externals = read_externals(blob)
    targets = {}
    occupied = set()
    for fix in read_fixups(blob, allow_unfixed_lidata=True):
        off = fix.offset
        if (fix.segment != segment or fix.width != 4 or fix.location != 9 or fix.relative
                or fix.frame != (1, 2) or fix.target[0] != 2 or fix.displacement
                or not 0 < fix.target[1] < len(externals) or off + 4 > size
                or occupied.intersection(range(off, off + 4))):
            raise ValueError(f'Unsupported DATA pointer at {off:#x}')
        symbol = externals[fix.target[1]]
        if symbol not in symbols:
            raise ValueError(f'Unknown DATA pointer target {symbol}')
        addend = struct.unpack_from('<I', payload, off)[0]
        target = symbols[symbol] + addend
        if not 0 <= target <= 0xffffffff:
            raise ValueError('DATA pointer overflow')
        struct.pack_into('<I', payload, off, target)
        targets[off] = target
        occupied.update(range(off, off + 4))
    return bytes(payload), targets
