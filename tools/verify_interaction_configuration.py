"""Check interaction defaults, shared frame state and replay's two keyboard fields."""
import argparse
from collections import Counter
from pathlib import Path

from le_fixups import read_le_fixups
from verify_animation_defaults import verify_scalars
from verify_c_leaf import DATA_OFFSETS
from verify_shared_data import check_bindings

DS, SIZE = 0x3bec, 280
RAW = 0x9b600 + DS
PUBLICS = [
    ('_video_default', 0), ('_video_widths', 4), ('_video_heights', 20), ('_vesa_dimensions', 64),
    ('_reserved_video_value', 168), ('_network_enabled', 172), ('_network_settings', 173),
    ('_reserved_setting', 174), ('_session_key_bindings', 176), ('_sample_rates', 195),
    ('_frame_status_mask', 223), ('_frame_recording_mode', 234), ('_sync_error', 238),
    ('_event_write_index', 240), ('_received_write_index', 244), ('_event_read_index', 248),
    ('_frame_view_scale_shift', 252), ('_timer_enabled', 253), ('_last_tick', 254),
    ('_input_clock', 258), ('_numinterpolations', 262), ('_startofdynamicinterpolations', 266),
    ('_viewed_player', 270), ('_saved_mouse_buttons', 272), ('_brightness', 274),
    ('_reserved_input_word', 276), ('_board_state_3d02', 278), ('_input_mode', 279),
]
# The video arrays and sample rates have no direct LE references in this image.
USES = {
    '_network_enabled': 7, '_network_settings': 1, '_frame_status_mask': 4,
    '_frame_recording_mode': 2, '_sync_error': 4, '_event_write_index': 8,
    '_received_write_index': 7, '_event_read_index': 9, '_frame_view_scale_shift': 7,
    '_timer_enabled': 4, '_last_tick': 12, '_input_clock': 6, '_numinterpolations': 12,
    '_startofdynamicinterpolations': 2, '_viewed_player': 35, '_saved_mouse_buttons': 5,
    '_brightness': 6, '_board_state_3d02': 2, '_input_mode': 5,
}
CONSUMERS = {
    'playrec': [
        ('_timer_enabled', 0), ('_frame_recording_mode', 0), ('_last_tick', 0), ('_input_clock', 0),
        ('_viewed_player', 0), ('_session_key_bindings', 15), ('_viewed_player', 0),
        ('_viewed_player', 0), ('_viewed_player', 0), ('_session_key_bindings', 14),
        ('_viewed_player', 0),
    ],
    'procfram': [
        ('_network_enabled', 0), ('_event_write_index', 0), ('_event_write_index', 0),
        ('_frame_status_mask', 0), ('_frame_status_mask', 0), ('_frame_recording_mode', 0),
    ],
    'sprview': [('_frame_status_mask', 0)],
    'faketick': [
        ('_last_tick', 0), ('_timer_enabled', 0), ('_last_tick', 0), ('_network_enabled', 0),
        ('_network_enabled', 0), ('_event_write_index', 0), ('_event_read_index', 0),
        ('_event_read_index', 0),
    ],
    'interp': [('_numinterpolations', 0)] * 6 + [
        ('_startofdynamicinterpolations', 0), ('_numinterpolations', 0),
    ],
}


def verify(exe, blob):
    report = verify_scalars(exe, blob, RAW, DS, SIZE, PUBLICS, allow_fills=True)
    offsets = dict(PUBLICS)
    for name in USES.keys() | {'_session_key_bindings'}:
        if DATA_OFFSETS[name] != DS + offsets[name]:
            raise ValueError(f'Unexpected configuration public offset for {name}')
    base = 0x80000 + DS
    expected = Counter({base + offsets[name]: count for name, count in USES.items()})
    expected.update(base + offsets['_session_key_bindings'] + key for key in (14, 15))
    seen = Counter(value for value in read_le_fixups(exe)['pointers'].values() if base <= value < base + SIZE)
    if seen != expected:
        raise ValueError('Unexpected configuration references')
    return report


def check_consumer(unit, blob):
    check_bindings(unit, blob, DS, SIZE, PUBLICS, CONSUMERS[unit])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    verify(args.exe.read_bytes(), (args.build / 'cfgdata.obj').read_bytes())
    for key in CONSUMERS:
        check_consumer(key, (args.build / (key + '.obj')).read_bytes())
    print(f'PASS: {SIZE} configuration bytes, {len(PUBLICS)} publics and {sum(USES.values()) + 2} references')
