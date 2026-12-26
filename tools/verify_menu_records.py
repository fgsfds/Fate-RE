"""Verify configuration and menu records with their strings against the original DATA image."""
from bind_initialized_data import bind_data_fields, verify_data_span
from match_objects import read_object
from omf_fixups import read_externals, read_fixups
from verify_c_leaf import DATA_OFFSETS, flat_frame_groups

# Pool and table extents, OMF fields, distinct captions used by records and public count.
RECORDS = {
    'setupdat': ('sound, video and launch options', 0x61c, 1380, 0x12cf0, 148, 13, 12, 85),
    'capmain': ('main menu', 0xc08, 380, 0x12e18, 828, 29, 20, 43),
    'cfgmenu': ('configuration menu', 0x10d8, 404, 0x138cc, 452, 24, 21, 45),
    'shutstat': ('game shutdown', 0x1348, 17, 0x13ba8, 8, 0, 0, 9),
    'dlgstate': ('difficulty, audio and control menus', 0x126c, 176, 0x13a90, 280, 12, 12, 21),
}


def bind_captions(table, data, pool, base, captions, externals, fixes, count):
    """Every field names a whole string in this object's own CONST segment."""
    labels = set(externals[1:])
    if (len(labels) != count or len(externals) != count + 1 or not labels <= captions.keys()
            or any(f.target[0] != 2 or any(data[f.offset:f.offset + 4]) for f in fixes)):
        raise ValueError('Unexpected menu label reference or addend')
    for label in labels:
        off = captions[label]
        if (not 0 <= off < len(pool) or not pool[off] or (off and pool[off - 1])
                or b'\0' not in pool[off:]):
            raise ValueError(f'Invalid caption start for {label}')
    addresses = {label: base + captions[label] for label in labels}
    payload, targets = bind_data_fields(table, data, externals, fixes, addresses)
    if len(set(targets.values())) != count:
        raise ValueError('Unreferenced menu caption')
    return payload, targets


# Unit, CODE size, CONST size and the ordered public names of all messages.
WITH_CODE = {
    'gameinit': ('art archive and allocation diagnostic', 514, 42,
                 ('_art_archive_filename', '_slime_allocation_error')),
    'frameprf': ('map terminator and extension', 700, 10,
                 ('_selection_terminator', '_selection_extension')),
    'itemsel': ('text archive filename and diagnostics', 334, 76,
                ('_text_archive_filename', '_text_seek_error', '_text_read_error')),
    'cdaudio': ('CD audio status messages', 2295, 60,
                ('_cd_paused_message', '_cd_resumed_message', '_cd_stopped_message', '_cd_reset_message')),
}


def code_constants(name, blob, layout=None):
    kind, size, length, names = WITH_CODE[name]
    segments, publics = read_object(blob)
    parts = [(i, s['name'], s['cls'], len(s['data'])) for i, s in enumerate(segments) if s and s['data']]
    if [p[1:] for p in parts] != [('_TEXT', 'CODE', size), ('CONST', 'DATA', length)]:
        raise ValueError(f'Unexpected {name} segments')
    code, pool = (p[0] for p in parts)
    if layout is not None and [(key, off) for seg, off, key in publics if seg == code] != layout:
        raise ValueError(f'Unexpected {name} CODE layout')
    anchor = DATA_OFFSETS[names[0]]
    if ([(seg, off, key) for seg, off, key in publics if seg != code]
            != [(pool, DATA_OFFSETS[key] - anchor, key) for key in names]
            or any(f.segment != code for f in read_fixups(blob))):
        raise ValueError(f'Unexpected {name} constants')
    return {'CONST': (kind, anchor, bytes(segments[pool]['data']), {}, set())}


UNITS = (*WITH_CODE, *RECORDS)


def sections(name, blob):
    from bind_audio_menu import DATA as audio
    from bind_difficulty_group import DATA as difficulty
    from bind_help_menu_group import DATA as help_menu
    from bind_main_menu import DATA as main
    from bind_menus import SETTINGS
    from bind_video_setup import DATA as video

    if name in WITH_CODE:
        return code_constants(name, blob)
    kind, base, size, start, length, sites, labels, total = RECORDS[name]
    segments, publics = read_object(blob)
    parts = [(i, s['name'], s['cls'], len(s['data'])) for i, s in enumerate(segments) if s and s['data']]
    if ([p[1:] for p in parts] != [('_DATA', 'DATA', length), ('CONST', 'DATA', size)]
            or flat_frame_groups(blob) != {2}):
        raise ValueError(f'Unexpected {name} segment layout')
    table, strings = (part[0] for part in parts)
    pool = bytes(segments[strings]['data'])
    data = segments[table]['data']
    offsets = DATA_OFFSETS | SETTINGS | main | audio | difficulty | help_menu | video
    offsets['_mouse_button_captions'] = 0x139e0
    if len(publics) != total or len({key for _, _, key in publics}) != total:
        raise ValueError(f'Unexpected {name} menu publics')
    captions = {}
    for seg, off, key in publics:
        if seg == strings and 0 <= off < size:
            captions[key] = off
            address = base + off
        elif seg == table and 0 <= off < length and key in offsets:
            address = start + off
        else:
            raise ValueError(f'Unexpected menu storage for {key}')
        if key in offsets and offsets[key] != address:
            raise ValueError(f'Menu public differs from its CODE reference for {key}')

    fixes = read_fixups(blob, allow_unfixed_lidata=True)
    if len(fixes) != sites:
        raise ValueError(f'Unexpected {name} menu field count')
    payload, targets = bind_captions(table, data, pool, base, captions, read_externals(blob), fixes, labels)
    return {'CONST': (kind + ' captions', base, pool, {}, set()),
            '_DATA': (kind + ' records', start, payload, targets, set())}


def verify(name, exe, blob, loaded=None, pointers=None):
    rows = []
    for segment, (kind, offset, payload, targets, _) in sections(name, blob).items():
        row = verify_data_span(exe, blob, name + '.obj', kind, offset, payload, targets,
                               loaded=loaded, pointers=pointers)
        rows.append(dict(row, object_segment=segment))
    return rows
