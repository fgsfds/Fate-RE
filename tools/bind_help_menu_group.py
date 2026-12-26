"""Bind the complete help menu, including the initializer and dense switch."""
from bind_melee_group import bind_menu_dispatch
from verify_c_leaf import DATA_OFFSETS

BASE, SIZE = 0x3a6e8, 568
PARTS = (
    (0, 107, 'initialize_help_menus_', None, 6),
    (107, 202, 'run_help_page_menu_', None, 4),
    (202, 280, 'run_first_help_pages_', None, 4),
    (280, 393, 'run_second_help_pages_', None, 6),
    (393, 451, 'run_help_submenu_', None, 4),
    (451, 452, None, 'compiler alignment', 0),
    (452, 468, None, 'compiler-generated jump table', 4),
    (468, 568, 'run_help_menu_', None, 5),
)
DATA = {'_help_entries': 0x17456c, '_help_selection': 0x17458c,
        '_help_menu_title': 0x1156}
DATA.update({k: DATA_OFFSETS[k] for k in (
    '_help_records', '_help_extra_records', '_help_extra_entries', '_help_back_records',
    '_help_back_entries', '_help_page_title', '_help_page_selection', '_help_back_title',
    '_back_selection')})
CALLS = {'run_menu_loop_': 0x3963b, 'run_first_help_pages_': 0x3a7b2,
         'run_second_help_pages_': 0x3a800, 'run_help_submenu_': 0x3a871}
CALLS['run_help_page_menu_'] = 0x3a753


def bind(blob):
    return bind_menu_dispatch(blob, BASE, PARTS, DATA, CALLS)
