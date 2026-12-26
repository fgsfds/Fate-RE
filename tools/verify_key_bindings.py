"""Check the keyboard module's string pool, initialized tables and OMF references."""
from collections import Counter

from bind_initialized_data import bind_data_fields, local_string, verify_data_span
from verify_c_leaf import DATA_OFFSETS, parsed_leaf_object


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
    anchor = local_string('run_key_binding_menu_', segments, field,
                          segments[code]['data'][field.offset-1:field.offset+4])
    strings = bytes(segments[pool]['data'])
    records, targets = bind_data_fields(
        tables, segments[tables]['data'], externals, (f for f in fixes if f.segment == tables),
        {k: DATA_OFFSETS[k] for k in (anchor, '_key_menu_rows')},
        constants={pool: (anchor, strings)})
    return {'CONST': (anchor, strings, {}), '_DATA': ('_key_scan_names', records, targets)}


def verify(exe, blob, loaded=None, pointers=None):
    rows = []
    for section, (anchor, payload, targets) in sections(blob).items():
        kind = 'keyboard menu strings' if section == 'CONST' else 'keyboard menu tables'
        row = verify_data_span(exe, blob, 'keyunit.obj', kind, DATA_OFFSETS[anchor], payload,
                               targets, loaded=loaded, pointers=pointers)
        rows.append(dict(row, object_segment=section))
    return rows
