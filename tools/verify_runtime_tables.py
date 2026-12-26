"""Check complete string runtime objects and the packed video mode map."""
from bind_initialized_data import bind_initialized_data, verify_data_span
from graphics_device_data import TABLES
from match_objects import read_object
from omf_fixups import read_fixups
from verify_c_leaf import DATA_OFFSETS


# The token cursor is module-private. The delimiter masks are a public constant.
STRINGS = {
    'rttok': ('strtok_', 149, '_DATA', '_nexttok', 4, 'token continuation pointer'),
    'delimmap': ('__setbits_', 62, 'CONST2', '__Bits', 8, 'delimiter bit masks'),
}
UNITS = (*STRINGS, 'gfxmode')


def sections(name, blob, *, layout=None):
    if name == 'gfxmode':
        # Each mode selects one complete row of 20 pointers in an adapter table.
        bases = {symbol: ds for _, ds, _, symbol in TABLES.values()}
        devices = {base + n for _, base, size, _ in TABLES.values() for n in range(0, size, 80)}
        payload, targets = bind_initialized_data(blob, '_video_device_table', 140, bases)
        if (set(targets) != set(range(2, 134, 6)) or not set(targets.values()) <= devices
                or payload[-8:] != b'\xff\xff' + bytes(6)):
            raise ValueError('Invalid mode map pointers, sentinel or alignment')
        return {'_DATA': ('graphics mode device map', DATA_OFFSETS['_video_device_table'],
                          payload, targets, set())}

    public, size, section, anchor, length, kind = STRINGS[name]
    segments, symbols = read_object(blob)
    parts = [(i, s['name'], s['cls'], len(s['data'])) for i, s in enumerate(segments) if s and s['data']]
    if [part[1:] for part in parts] != [('_TEXT', 'CODE', size), (section, 'DATA', length)]:
        raise ValueError(f'Unexpected {name} segments')
    code, data = (part[0] for part in parts)
    expected = [(code, 0, public)]
    if name == 'delimmap':
        expected.append((data, 0, anchor))
    if (symbols != expected or (layout is not None and layout != [(public, 0)])
            or any(fix.segment != code for fix in read_fixups(blob))):
        raise ValueError(f'Unexpected {name} public layout or DATA relocation')
    return {section: (kind, DATA_OFFSETS[anchor], bytes(segments[data]['data']), {}, set())}


def verify(name, exe, blob, loaded=None, pointers=None):
    rows = []
    for segment, (kind, offset, payload, targets, _) in sections(name, blob).items():
        row = verify_data_span(exe, blob, name + '.obj', kind, offset, payload, targets,
                               loaded=loaded, pointers=pointers)
        rows.append(dict(row, object_segment=segment))
    return rows
