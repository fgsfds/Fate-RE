"""Check stored actor defaults, template records and waypoint consumers."""
import argparse
from collections import Counter
from pathlib import Path

from le_fixups import read_le_fixups
from verify_animation_defaults import verify_scalars
from verify_c_leaf import DATA_OFFSETS, SAVE_FIELD_LAYOUT
from verify_shared_data import check_bindings


DS, SIZE = 0x225d, 2431
RAW = 0x9b600 + DS
PUBLICS = [
    ('_effect_count', 0), ('_effect_speed', 2), ('_status_flag', 4),
    ('_status_left_tenths', 6), ('_toggled_mode', 8), ('_item_enabled', 10),
    ('_item_stock', 26), ('_item_alternate_stock', 42), ('_player_action', 58),
    ('_loop_toggle_b', 60), ('_advance_clock', 62), ('_patrol_points', 64),
    ('_actor_templates', 2112),
]
# Incoming references by field. No source site or relocation order is prescribed.
SCALARS = (14, 6, 7, 8, 5)
ENABLED = (6, 4, 5, 6, 1, 1, 1, 1)
STOCK = (12, 5, 9, 11, 1, 1, 1, 1)
ALTERNATE = (9, 0, 1, 0, 0, 0, 0, 0)
CLOCKS = (15, 5, 28)
TEMPLATE_FIELDS = (0, 6, 21, 2, 3, 4, 5, 6, 7, 8, 11, 13, 15, 17, 19, 25)
CONSUMERS = {
    'agoal0': [('_patrol_points', 0), ('_patrol_points', 4)],
    'boardact': [('_actor_templates', offset) for offset in TEMPLATE_FIELDS],
    'svread': [(name, 0) for name, _ in PUBLICS],
    'svwrite': [(name, 0) for name, _ in PUBLICS],
    'loadslot': [(name, 0) for name, _ in PUBLICS],
    'saveslot': [(name, 0) for name, _ in PUBLICS],
}


def verify(exe, blob):
    result = verify_scalars(exe, blob, RAW, DS, SIZE, PUBLICS, allow_fills=True)
    for name, offset in PUBLICS:
        if DATA_OFFSETS[name] != DS + offset:
            raise ValueError(f'Unexpected actor state offset for {name}')
    # Both directions must cover the same objects with the declared sizes.
    ends = [off for _, off in PUBLICS[1:]] + [SIZE]
    fields = [(name, DS + off, end - off) for (name, off), end in zip(PUBLICS, ends, strict=True)]
    for routine in SAVE_FIELD_LAYOUT['routines']:
        transfers = [('_' + r['name'], r['data_offset'], r['size']) for run in routine['runs']
                     for r in run['records'] if DS <= r['data_offset'] < DS + SIZE]
        if transfers != fields:
            raise ValueError('Mismatched GAMEDATA actor transfers')
    base = 0x80000 + DS
    words = SCALARS + ENABLED + STOCK + ALTERNATE + CLOCKS
    expected = Counter({base + i * 2: n for i, n in enumerate(words) if n})
    # Three waypoint routines use x and y. GAMEDATA also reads and writes both arrays.
    expected.update({base + 64: 5, base + 68: 3, base + 2112: 2})
    expected.update(base + 2112 + off for off in TEMPLATE_FIELDS)
    seen = Counter(value for value in read_le_fixups(exe)['pointers'].values() if base <= value < base + SIZE)
    if seen != expected:
        raise ValueError('Unexpected actor state references')
    return result


def check_consumer(unit, blob):
    check_bindings(unit, blob, DS, SIZE, PUBLICS, CONSUMERS[unit])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    verify(args.exe.read_bytes(), (args.build / 'actstate.obj').read_bytes())
    for key in CONSUMERS:
        check_consumer(key, (args.build / (key + '.obj')).read_bytes())
    print(f'PASS: {SIZE} actor state bytes, {len(PUBLICS)} publics and {sum(map(len, CONSUMERS.values()))} operands')
