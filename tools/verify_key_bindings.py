"""Check the keyboard module's string pool, initialized tables and OMF references."""
import hashlib
import struct
from collections import Counter

from bind_initialized_data import bind_data_fields
from verify_c_leaf import DATA_OFFSETS, parsed_leaf_object


def pool_anchor(segments, fix, operand):
    """The label shown while waiting for a scan code is the empty string."""
    kind, index = fix.target
    if (kind != 0 or not 0 < index < len(segments) or fix.relative or fix.width != 4
            or fix.location != 9 or fix.frame != (1, 2) or fix.displacement or operand != bytes(4)):
        raise ValueError('Unexpected key menu string reference')
    pool = segments[index]
    if (pool['name'] != 'CONST' or pool['cls'] != 'DATA'
            or len(pool['data']) != 719 or pool['data'][0]):
        raise ValueError('Unexpected key menu string pool')
    return '_key_blank_name'


def sections(blob, *, layout=None):
    """Read the two complete DATA segments from the same object as the menu."""
    segments, publics, externals, flat, fixes = parsed_leaf_object(blob)
    parts = [(k, s['name'], s['cls'], len(s['data'])) for k, s in enumerate(segments)
             if s and s['data']]
    if ([item[1:] for item in parts] != [('_TEXT', 'CODE', 889), ('CONST', 'DATA', 719),
                                         ('_DATA', 'DATA', 1807)] or flat != {2}):
        raise ValueError('Unexpected key module layout')
    code, pool, tables = (item[0] for item in parts)
    if layout is not None and [(name, off) for s, off, name in publics if s == code] != layout:
        raise ValueError('Unexpected keyboard CODE publics or function order')
    storage = [(s, off, name) for s, off, name in publics if s != code]
    base = DATA_OFFSETS['_key_scan_names']
    if storage != [(tables, 0, '_key_scan_names'), (tables, 1024, '_key_actions'),
                   (tables, 1224, '_key_reserved'), (tables, 1232, '_default_key_bindings'),
                   (tables, 1257, '_active_key_bindings'), (tables, 1282, '_key_records')]:
        raise ValueError('Unexpected key module DATA definitions')
    for _, off, name in storage:
        if name != '_key_reserved' and DATA_OFFSETS[name] != base + off:
            raise ValueError(f'Inconsistent key module DATA address for {name}')
    if Counter(f.segment for f in fixes) != {code: 71, tables: 306}:
        raise ValueError('Unexpected key module OMF counts')
    local = [f for f in fixes if f.segment == code and f.target[0] == 0]
    if len(local) != 1 or local[0].target != (0, pool):
        raise ValueError('Expected one menu reference to the key string pool')
    field = local[0]
    anchor = pool_anchor(segments, field, segments[code]['data'][field.offset:field.offset+4])
    strings = bytes(segments[pool]['data'])
    records, targets = bind_data_fields(
        tables, segments[tables]['data'], externals, (f for f in fixes if f.segment == tables),
        {k: DATA_OFFSETS[k] for k in (anchor, '_key_menu_rows')},
        constants={pool: (anchor, strings)})
    return {'CONST': (anchor, strings, {}), '_DATA': ('_key_scan_names', records, targets)}


def verify(exe, blob, loaded=None, pointers=None):
    if loaded is None:
        from check_start_hook import image
        loaded = image(exe)
    if pointers is None:
        from le_fixups import read_le_fixups
        pointers = read_le_fixups(exe)['pointers']
    rows = []
    for section, (anchor, payload, targets) in sections(blob).items():
        offset = DATA_OFFSETS[anchor]
        address = 0x80000 + offset
        raw = 0x9b600 + offset
        size = len(payload)
        expected = {address + site: 0x80000 + value for site, value in targets.items()}
        observed = {k: v for k, v in pointers.items() if address <= k < address + size}
        if observed != expected or exe[raw:raw+size] != payload:
            raise ValueError(f'Keyboard {section} bytes or LE targets differ')
        relocated = bytearray(payload)
        for site, value in expected.items():
            struct.pack_into('<I', relocated, site - address, value)
        if loaded[address:address+size] != relocated:
            raise ValueError(f'Keyboard {section} loaded bytes differ')
        rows.append(dict(kind='keyboard menu strings' if section == 'CONST' else 'keyboard menu tables',
                         object='keyunit.obj', object_segment=section, bytes=size,
                         object_sha256=hashlib.sha256(blob).hexdigest(),
                         payload_sha256=hashlib.sha256(payload).hexdigest(),
                         raw_offset=hex(raw), ds_offset=hex(offset), le_targets=len(targets)))
    return rows
