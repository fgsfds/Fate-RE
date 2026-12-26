"""Bind the complete audio menu, including the initializer and dense switch."""
from bind_melee_group import bind_menu_dispatch
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

BASE, SIZE = 0x3af04, 304
PARTS = (
    (0, 39, 'initialize_audio_menu_', None, 2),
    (39, 40, None, 'compiler alignment', 0),
    (40, 60, None, 'compiler-generated jump table', 5),
    (60, 304, 'run_audio_menu_', None, 17),
)
DATA = {'_audio_entries': 0x1745e8, '_audio_menu_selection': 0x1745fc, '_audio_menu_title': 0x12d6}
DATA['_audio_records'] = DATA_OFFSETS['_audio_records']
CALLS = {name: FUNCTION_ADDRESSES[name] for name in (
    'run_menu_loop_', 'get_audio_flag_a_', 'get_audio_flag_b_',
    'set_audio_flag_a_', 'set_audio_flag_b_', 'get_audio_level_a_', 'get_audio_level_b_',
    'set_audio_level_a_', 'set_audio_level_b_',
)}


def bind(blob):
    return bind_menu_dispatch(blob, BASE, PARTS, DATA, CALLS)
