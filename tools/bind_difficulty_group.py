"""Bind the complete difficulty menu, including the initializer and dense switch."""
from bind_melee_group import bind_menu_dispatch
from verify_c_leaf import DATA_OFFSETS

BASE, SIZE = 0x3ae44, 192
PARTS = (
    (0, 39, 'initialize_difficulty_menu_', None, 2),
    (39, 40, None, 'compiler alignment', 0),
    (40, 56, None, 'compiler-generated jump table', 4),
    (56, 192, 'run_difficulty_menu_', None, 8),
)
DATA = {'_difficulty_entries': 0x1745d0, '_difficulty_selection': 0x1745e0,
        '_difficulty_divisor': 0x7deec, '_difficulty_menu_title': 0x128b}
DATA['_difficulty_records'] = DATA_OFFSETS['_difficulty_records']
CALLS = {'run_menu_loop_': 0x3963b}


def bind(blob):
    return bind_menu_dispatch(blob, BASE, PARTS, DATA, CALLS)
