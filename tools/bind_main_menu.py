"""Bind the whole main menu and its eight compiler-generated case labels."""
from bind_melee_group import bind_switch_group


BASE, SIZE, PREFIX = 0x3a128, 541, 32
ENTRY = BASE + PREFIX
DATA = {
    '_difficulty_divisor': 0x7deec,
    '_game_in_progress': 0x772b8,
    '_loaded_game_ready': 0x77114,
    '_loading_caption': 0xd7c,
    '_loading_caption_columns': 0x12df8,
    '_main_entries': 0x173ff0,
    '_main_menu_selection': 0x1740ec,
    '_main_menu_title': 0xd72,
    '_menu_animation_clock': 0x13150,
    '_menu_dispatch_active': 0x77118,
    '_menu_loop_state': 0x12dd4,
    '_menu_saved_tick': 0x3cea,
    '_new_game_requested': 0x2265,
    '_pause_entries': 0x174028,
    '_presentation_height': 0x287e8c,
    '_presentation_width': 0x287e90,
    '_totalclock': 0x287e88,
}
FUNCTIONS = {
    'cache_menu_tiles_': 0x39488,
    'clearview_': 0x5cd99,
    'confirm_menu_action_': 0x3a0ce,
    'draw_menu_text_': 0x386d3,
    'menu_selection_return_': 0x3947f,
    'new_game_disabled_': 0x3a6e5,
    'nextpage_': 0x4b496,
    'preload_game_tiles_': 0x3b14b,
    'reset_menu_animation_clock_': 0x390bc,
    'rotatesprite_': 0x57181,
    'run_difficulty_menu_': 0x3ae7c,
    'run_help_menu_': 0x3a8bc,
    'run_load_game_menu_': 0x39f1f,
    'run_menu_loop_': 0x3963b,
    'run_options_menu_': 0x397f4,
    'run_save_game_menu_': 0x39d95,
}


def bind(blob, loaded=False, base=BASE):
    code, data, refs, calls = bind_switch_group(
        blob, base=base, loaded=loaded, symbol='dispatch_main_menu_',
        prefix_size=PREFIX, data_targets=DATA, call_targets=FUNCTIONS)
    if (len(code), len(data), len(refs), len(calls)) != (SIZE, 29, 9, 18):
        raise ValueError('Unexpected main menu extent or fixup counts')
    if refs[20] != refs[24] or len(set(refs[k] for k in range(0, PREFIX, 4))) != 7:
        raise ValueError('The two resume choices must share one case')
    for site, destination in calls.items():
        tail = destination == FUNCTIONS['menu_selection_return_']
        if code[site - 1] != (0xe9 if tail else 0xe8) or tail != (site == SIZE - 4):
            raise ValueError('Unexpected main menu call or shared return')
        displacement = int.from_bytes(code[site:site+4], 'little', signed=True)
        if base + site + 4 + displacement != destination:
            raise ValueError('Main menu branch must target the function entry')
    return code, data, refs, calls
