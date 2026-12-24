"""Verify the complete menu unit, including alignment and three jump tables."""
from bind_main_menu import DATA as MAIN_DATA, FUNCTIONS as MAIN_CALLS, verify_dispatch
from bind_melee_group import bind_switch_groups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES


BASE, SIZE = 0x390bc, 4745
TABLE = 'compiler-generated jump table'
ALIGN = 'compiler alignment'
# Contiguous ownership, in compiler order. The last column counts absolute
# OMF fields for comparison with the LE. No resolved jumps need rebinding.
PARTS = (
    (0, 11, 'reset_menu_animation_clock_', None, 1),
    (11, 135, 'advance_menu_animation_', None, 12),
    (135, 377, 'draw_menu_selection_marker_', None, 9),
    (377, 972, 'update_menu_selection_', None, 35),
    (972, 1109, 'cache_menu_tiles_', None, 7),
    (1109, 1407, 'draw_menu_frame_', None, 8),
    (1407, 1690, 'run_menu_loop_', None, 19),
    (1690, 1692, None, ALIGN, 0),
    (1692, 1712, None, TABLE, 5),
    (1712, 1823, 'run_settings_menu_', None, 6),
    (1823, 1824, None, ALIGN, 0),
    (1824, 1848, None, TABLE, 6),
    (1848, 2004, 'run_options_menu_', None, 12),
    (2004, 2374, 'edit_save_slot_name_', None, 17),
    (2374, 2953, 'render_save_slot_preview_', None, 51),
    (2953, 3023, 'draw_save_slot_preview_', None, 3),
    (3023, 3134, 'write_save_slot_preview_', None, 5),
    (3134, 3289, 'read_save_slot_preview_', None, 5),
    (3289, 3683, 'run_save_game_menu_', None, 26),
    (3683, 4114, 'run_load_game_menu_', None, 31),
    (4114, 4203, 'confirm_menu_action_', None, 4),
    (4203, 4204, None, ALIGN, 0),
    (4204, 4236, None, TABLE, 8),
    (4236, SIZE, 'dispatch_main_menu_', None, 30),
)


def public_groups():
    for index, (entry, end, symbol, _, _) in enumerate(PARTS):
        if symbol:
            start = PARTS[index - 1][0] if index and PARTS[index - 1][3] == TABLE else entry
            yield start, entry - start, end, symbol


TABLES = tuple(public_groups())
SETTINGS = {
    '_settings_entries': 0x1740d0, '_settings_selection': 0x1740cc, '_settings_menu_title': 0xc77,
    '_gore_mode': 0x770f8, '_options_entries': 0x174010, '_options_selection': 0x1740e8,
    '_options_menu_title': 0xcf7, '_gore_on_caption': 0xc4f, '_gore_off_caption': 0xd04,
}
CALLS = {
    'run_keyboard_settings_': 0x3a65c, 'run_mouse_settings_': 0x3ade2,
    'save_game_configuration_': 0x38291, 'run_audio_menu_': 0x3af40, 'run_control_limits_menu_': 0x3b05b,
}


def function_view(bound, symbol):
    """View one public and its switch prefix for a focused behavior fixture."""
    start, _, end, _ = next(spec for spec in TABLES if spec[3] == symbol)
    code, *maps = bound
    return (code[start:end], *({k - start: v for k, v in fields.items() if start <= k < end}
                               for fields in maps))


def bind(blob, loaded=False, base=BASE, *, offsets=None):
    group = bind_switch_groups(
        blob, base=base, loaded=loaded, tables=TABLES,
        data_targets=DATA_OFFSETS | SETTINGS | MAIN_DATA | (offsets or {}),
        call_targets=FUNCTION_ADDRESSES | CALLS | MAIN_CALLS)
    if len(group[0]) != SIZE or tuple(map(len, group[1:])) != (278, 22, 105):
        raise ValueError('Unexpected menu unit extent or fixup counts')
    verify_dispatch(*function_view(group, 'dispatch_main_menu_'), base + TABLES[-1][0])
    return group
