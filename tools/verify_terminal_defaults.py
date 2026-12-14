"""Check the initialized inventory and terminal tables and the consumers of their shared storage."""
import argparse
from collections import Counter
from pathlib import Path

from le_fixups import read_le_fixups
from verify_animation_defaults import verify_scalars
from verify_c_leaf import DATA_OFFSETS
from verify_shared_data import check_bindings

DS = 0x3e04
RAW = 0x9b600 + DS
SIZE = 3864
PUBLICS = [
    ('_animatecnt', 0), ('_main_finished', 4), ('_release_timer', 8), ('_reserved_timer_word', 10),
    ('_inventory_scroll', 12), ('_button_latch', 14), ('_item_groups', 16), ('_teleport_terminals', 112),
    ('_inventory_override', 3856), ('_previous_override', 3858), ('_saved_status_right', 3860),
]
# The timer's adjacent word has no observed reference. All six terminal fields
# are addressed from the same array, with the board and slot selected at runtime.
USES = {
    '_animatecnt': 13, '_main_finished': 2, '_release_timer': 6, '_inventory_scroll': 12,
    '_button_latch': 3, '_item_groups': 6, '_inventory_override': 4, '_previous_override': 2,
    '_saved_status_right': 2,
}
CONSUMERS = {
    'telterm': [('_teleport_terminals', field) for field in range(0, 24, 4)],
    'savboard': [('_animatecnt', 0)],
}


def verify(exe, blob):
    report = verify_scalars(exe, blob, RAW, DS, SIZE, PUBLICS, allow_fills=True)
    for name, offset in PUBLICS:
        if name != '_reserved_timer_word' and DATA_OFFSETS[name] != DS + offset:
            raise ValueError(f'Unexpected terminal or inventory public offset for {name}')
    base = 0x80000 + DS
    expected = Counter({0x80000 + DATA_OFFSETS[name]: count for name, count in USES.items()})
    expected.update(0x80000 + DATA_OFFSETS[name] + field for name, field in CONSUMERS['telterm'])
    seen = Counter(value for value in read_le_fixups(exe)['pointers'].values() if base <= value < base + SIZE)
    if seen != expected:
        raise ValueError('Unexpected terminal or inventory references')
    return report


def check_consumer(unit, blob):
    check_bindings(unit, blob, DS, SIZE, PUBLICS, CONSUMERS[unit])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    verify(args.exe.read_bytes(), (args.build / 'termdata.obj').read_bytes())
    for key in CONSUMERS:
        check_consumer(key, (args.build / (key + '.obj')).read_bytes())
    print(f'PASS: {SIZE} terminal and inventory bytes, {len(PUBLICS)} publics and 56 references')
