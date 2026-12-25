"""Check the shared menu unit and select its final three switch tables."""
from hashlib import sha256

from bind_main_menu import DATA as MAIN_DATA, FUNCTIONS as MAIN_CALLS, verify_dispatch
from bind_melee_group import bind_switch_groups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, parsed_leaf_object, parsed_record_digest


BASE, SIZE = 0x390bc, 4745
# The first ten functions have normal LEAF placements. Their shared
# epilogues also serve the menu functions after the private row renderer.
# Its six existing compiler passes still supply the linked renderer.
UNIT = 0x383a0
PREFIX = BASE - UNIT
ROW_TABLE = 1796
PRESENTATION = (
    (0, 'trim_and_uppercase_'), (50, 'initialize_game_menus_'),
    (249, 'menu_glyph_tile_'), (366, 'draw_status_banner_'),
    (596, 'draw_small_tile_text_'), (819, 'draw_menu_text_'),
    (1120, 'request_menu_redraw_'), (1128, 'draw_intro_screen_'),
    (1335, 'draw_animated_intro_'), (1654, 'show_intro_'),
)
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
LAYOUT = (tuple((start, 0, end, name) for (start, name), end in zip(
    PRESENTATION, [position for position, _ in PRESENTATION[1:]] + [ROW_TABLE - 2], strict=True))
    + ((ROW_TABLE, 28, PREFIX, 'menu_shared_return_'),)
    + tuple((PREFIX + start, size, PREFIX + end, name) for start, size, end, name in TABLES))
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


def check_shared_returns(code):
    # Verify the actual WCC near jumps and the destinations they share.
    # Neither an instruction nor its displacement is supplied by the binder.
    if len(code) < PREFIX + 1692:
        raise ValueError('Truncated shared menu returns')
    # A cached tile skips the tail call via the selection marker's RET.
    end = PREFIX + 1099
    if (code[end - 6:end - 4] != b'\x0f\x85'
            or end + int.from_bytes(code[end - 4:end], 'little', signed=True) != PREFIX + 376
            or code[PREFIX + 376] != 0xc3):
        raise ValueError('Invalid menu tile cache exit')
    for end, target, tail in (
        (596, 4321, '5d5f5e5a595bc3'),       # banner -> selection
        (1335, 4321, '5d5f5e5a595bc3'),      # intro -> selection
        (1654, 588, '83c404e9'),              # animated intro -> banner
        (PREFIX, 813, '5d5f5ec20400'),        # row renderer -> small text
        (PREFIX + 1407, 813, '5d5f5ec20400'), # frame -> small text
        (PREFIX + 1690, 813, '5d5f5ec20400'), # loop -> small text
    ):
        restore = bytes.fromhex(tail)
        if (code[end - 5] != 0xe9
                or end + int.from_bytes(code[end - 4:end], 'little', signed=True) != target
                or code[target:target + len(restore)] != restore):
            raise ValueError('Invalid shared menu return')


def bind(blob, loaded=False, base=BASE, *, offsets=None):
    code, *maps = bind_switch_groups(
        blob, base=base - PREFIX, loaded=loaded, tables=LAYOUT,
        data_targets=DATA_OFFSETS | SETTINGS | MAIN_DATA | (offsets or {}),
        call_targets=FUNCTION_ADDRESSES | CALLS | MAIN_CALLS)
    if len(code) != PREFIX + SIZE or tuple(map(len, maps)) != (404, 30, 162):
        raise ValueError('Unexpected complete menu unit extent or fixup counts')
    check_shared_returns(code)
    segments, _, externals, flat, fixups = parsed_leaf_object(bytes(blob))
    records = tuple(fix for fix in fixups if fix.offset < PREFIX)
    context = segments[1]['data'][ROW_TABLE - 2:PREFIX]
    if (sha256(context).hexdigest() != '57743d7507221664e69c123014699820db8f7c6c603cd4242835469c6f2d4207'
            or parsed_record_digest(externals, flat, records) !=
            '17906026780b379c86995e8c2fb37490b34aef717f279659e3764f271e8ca0ad'):
        raise ValueError('Unexpected menu presentation context or OMF records')
    if any(site < PREFIX < site + 4 for values in maps for site in values):
        raise ValueError('Menu fixup crosses placement boundary')
    group = (code[PREFIX:], *({k - PREFIX: v for k, v in fields.items() if k >= PREFIX}
                               for fields in maps))
    if tuple(map(len, group[1:])) != (278, 22, 102):
        raise ValueError('Unexpected menu switch group fixup counts')
    verify_dispatch(*function_view(group, 'dispatch_main_menu_'), base + TABLES[-1][0])
    return group
