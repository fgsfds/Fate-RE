"""Verify source-defined animation initial values, without claiming final linkage."""
import argparse
import hashlib
import json
from pathlib import Path
from compare_exe import TARGET_SHA256
from check_start_hook import image
from le_fixups import read_le_fixups
from match_objects import read_object
from omf_fixups import read_externals, read_fixups
from research_startup import layout

SIZE, DS, RAW = 13, 0x12d84, 0xae384
PUBLICS = [('_prestep_value', 0), ('_prestep_direction', 4),
           ('_prestep_speed', 8), ('_prestep_hold', 12)]


FRAME_RAW, FRAME_DS, FRAME_BYTES = 0xaddf4, 0x127f4, 1076
FRAME_PUBLICS = [
    ('_encounter_defaults', 0), ('_board5_actors', 36), ('_board5_destinations', 44),
    ('_board7_key_consumed', 76), ('_board7_reset', 80), ('_board7_present', 82),
    ('_board7_previous_present', 84), ('_board7_trigger_sectors', 86),
    ('_weapon_frame_tail', 118), ('_weapon_animations', 884),
]


def verify_frames(exe, blob):
    return verify_scalars(exe, blob, FRAME_RAW, FRAME_DS, FRAME_BYTES, FRAME_PUBLICS,
                          allow_fills=True)


def verify(exe, blob):
    return verify_scalars(exe, blob, RAW, DS, SIZE, PUBLICS)


def verify_archive(exe, blob):
    fields = [('_text_archive_open', 0), ('_text_archive_handle', 4),
              ('_text_archive_index', 8), ('_text_archive_records', 12),
              ('_text_archive_record', 16)]
    return verify_scalars(exe, blob, 0xae394, 0x12d94, 62, fields, allow_fills=True)


def verify_menu(exe, blob):
    fields = [('_menu_loop_state', 0), ('_menu_reserved', 4), ('_menu_first_row_y', 8),
              ('_menu_tile_frame', 12), ('_menu_color_frame', 16), ('_menu_font_zoom', 20),
              ('_small_text_character_widths', 32), ('_menu_row_height', 44), ('_menu_plain_row_height', 56)]
    return verify_scalars(exe, blob, 0xae3d4, 0x12dd4, 68, fields)


def verify_levels(exe, blob):
    fields = [('_loop_last_tick', 0), ('_last_sequence_clock', 4), ('_last_frame_tick', 8),
              ('_show_left_icon', 12), ('_show_middle_icon', 14), ('_show_right_icon', 16),
              ('_horizontal_run_toggle', 18), ('_destination_level', 20), ('_level_names', 21)]
    return verify_scalars(exe, blob, 0x9d62c, 0x202c, 561, fields, allow_fills=True)


def verify_navigation(exe, blob):
    return verify_scalars(exe, blob, 0xa031c, 0x4d1c, 56008, [('_board_path_data', 0)])


SLOT_PUBLICS = [
    ('_load_slot_format', 0), ('_load_basename', 7), ('_load_mode', 16),
    ('_save_loaded_message', 19), ('_save_slot_format', 32),
    ('_save_basename', 39), ('_save_mode', 48), ('_save_saved_message', 51),
]


def verify_slot_strings(exe, blob):
    return verify_scalars(exe, blob, 0x9bbdc, 0x5dc, 63, SLOT_PUBLICS)


# Only single-segment DATA objects with no external bindings qualify here.
# Use the same bounds, public layouts and LE checks for both validation modes.
def verify_sprite_defaults(exe, blob):
    from verify_sprite_defaults import verify as check_defaults
    return check_defaults(exe, blob)


def verify_sequence_messages(exe, blob):
    from verify_sequence_messages import verify as check_messages
    return check_messages(exe, blob)


def verify_terminal_defaults(exe, blob):
    from verify_terminal_defaults import verify as check_terminals
    return check_terminals(exe, blob)


def verify_actor_state(exe, blob):
    from verify_actor_initial_state import verify as check_actors
    return check_actors(exe, blob)


def verify_configuration(exe, blob):
    from verify_interaction_configuration import verify as check_configuration
    return check_configuration(exe, blob)


SCALAR_OBJECTS = {
    'animdefs': verify, 'arcdefs': verify_archive, 'menudefs': verify_menu,
    'lvldefs': verify_levels, 'navdata': verify_navigation, 'framedat': verify_frames,
    'svtext': verify_slot_strings, 'sprdefs': verify_sprite_defaults,
    'seqtexts': verify_sequence_messages, 'termdata': verify_terminal_defaults,
    'actstate': verify_actor_state, 'cfgdata': verify_configuration,
}


def verify_scalars(exe, blob, raw, ds, size, symbols, *, allow_fills=False):
    if hashlib.sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Unknown FATE.EXE')
    # For iterated records the bounded reader itself requires full, contiguous
    # storage and rejects external symbol and fixup records before expansion.
    segments, publics = read_object(blob, scalar_size=size if allow_fills else None)
    allocated = [(i, s) for i, s in enumerate(segments[1:], 1) if s['data']]
    if len(allocated) != 1:
        raise ValueError('Expected one initialized scalar segment')
    index, segment = allocated[0]
    if (segment['name'], segment['cls'], len(segment['data'])) != ('_DATA', 'DATA', size):
        raise ValueError('Unexpected scalar storage')
    if not allow_fills:
        initialized, _ = layout(blob)
        if initialized != {index: set(range(size))}:
            raise ValueError('Scalar payload must be entirely initialized')
        if read_fixups(blob) or read_externals(blob) != [None]:
            raise ValueError('Unexpected scalar dependency or fixup')
    if publics != [(index, offset, name) for name, offset in symbols]:
        raise ValueError('Scalar public layout differs')
    payload = bytes(segment['data'])
    if payload != exe[raw:raw+size] or payload != image(exe)[0x80000+ds:0x80000+ds+size]:
        raise ValueError('Scalars differ from original DATA')
    if any(0x80000+ds <= site < 0x80000+ds+size for site in read_le_fixups(exe)['pointers']):
        raise ValueError('Unexpected relocation inside scalars')
    return dict(target_sha256=TARGET_SHA256, object_sha256=hashlib.sha256(blob).hexdigest(),
                payload_sha256=hashlib.sha256(payload).hexdigest(), bytes=size,
                raw_offset=hex(raw), ds_offset=hex(ds), code_bytes=0, le_targets=0,
                publics={name: hex(ds+offset) for name, offset in symbols},
                original_module_boundary_unresolved=True,
                final_linked_placement_verified=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.executable.read_bytes(), args.object.read_bytes())
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8', newline='\n')
    print('PASS: four animation defaults, 13 exact initialized DATA bytes, no CODE or relocations')
