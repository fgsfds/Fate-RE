"""Pinned Watcom context, binding namespaces and selected original placements."""
import sys
import guarded_switch_sections as guarded

PUBLIC = 'menu_local52_'
PREFIX = 28
SECTIONS = (
    ('menu_local52_38b2f_', 159, 163, 232239),
    ('menu_local52_38c25_', 404, 415, 232485),
    ('menu_local52_38c32_', 417, 419, 232498),
    ('menu_local52_38c7a_', 492, 494, 232570),
    ('menu_local52_38caf_', 556, 560, 232623),
    ('menu_local52_38cbb_', 568, 576, 232635),
    ('menu_local52_38d04_', 627, 635, 232708),
    ('menu_local52_38d0e_', 637, 644, 232718),
    ('menu_local52_38d17_', 646, 668, 232727),
    ('menu_local52_38d2d_', 672, 679, 232749),
    ('menu_local52_38d37_', 679, 681, 232759),
    ('menu_local52_38d39_', 684, 702, 232761),
    ('menu_local52_38d4b_', 702, 715, 232779),
    ('menu_local52_38d5a_', 715, 719, 232794),
    ('menu_local52_38d76_', 744, 752, 232822),
    ('menu_local52_38d89_', 757, 761, 232841),
    ('menu_local52_38de8_', 848, 852, 232936),
    ('menu_local52_38e1f_', 903, 914, 232991),
    ('menu_local52_38e2e_', 918, 921, 233006),
    ('menu_local52_38e4a_', 946, 948, 233034),
    ('menu_local52_38e52_', 956, 962, 233042),
    ('menu_local52_38e5e_', 966, 970, 233054),
    ('menu_local52_38e64_', 972, 973, 233060),
    ('menu_local52_38e67_', 1572, 1579, 233063),
    ('menu_local52_38e6e_', 1579, 1583, 233070),
    ('menu_local52_38e82_', 989, 992, 233090),
    ('menu_local52_38e89_', 996, 1002, 233097),
    ('menu_local52_38e93_', 1006, 1010, 233107),
    ('menu_local52_38e99_', 1012, 1013, 233113),
    ('menu_local52_38e9c_', 1017, 1028, 233116),
    ('menu_local52_38ed4_', 1168, 1172, 233172),
    ('menu_local52_38eee_', 1196, 1200, 233198),
    ('menu_local52_38f0f_', 1235, 1249, 233231),
    ('menu_local52_38f90_', 1365, 1368, 233360),
    ('menu_local52_38fa0_', 1381, 1385, 233376),
    ('menu_local52_38fec_', 1416, 1424, 233452),
    ('menu_local52_39006_', 1442, 1446, 233478),
    ('menu_local52_390a0_', 1049, 1057, 233632),
)
GROUP_SIZE = 1588
CONTEXT_SHA256 = 'b4cd92fb9323b72ffe916606b82e43fd19b922c95a3dde00388c966a8b67fbaf'
EXTERNALS = (None, '_presentation_height', '_presentation_width', 'rotatesprite_', '_options_entries', '_difficulty_entries', '_demo_entries', '_help_entries', '_confirm_entries', '_controller_entries', '_mouse_entries', '_mouse_button_entries', '_menu_row_height', '_audio_entries', '_limits_entries', '_help_extra_entries', '_key_confirm_entries', '_menu_first_row_y', '_editing_save_slot_name', '_menu_color_frame', 'draw_menu_text_', 'strlen_', '_small_text_character_widths', '_menu_plain_row_height', '_pause_entries', '_tilesizx', '_menu_on_caption', '_menu_off_caption')
FLAT_GROUPS = [2]
DATA = {'_presentation_height': 2653836, '_presentation_width': 2653840, '_options_entries': 1523728, '_difficulty_entries': 1525200, '_demo_entries': 1525084, '_help_entries': 1525100, '_confirm_entries': 1523688, '_controller_entries': 1523920, '_mouse_entries': 1525180, '_mouse_button_entries': 1525168, '_audio_entries': 1525224, '_limits_entries': 1525256, '_help_extra_entries': 1525120, '_key_confirm_entries': 1524192, '_editing_save_slot_name': 78158, '_menu_color_frame': 77284, '_small_text_character_widths': 77300, '_pause_entries': 1523752, '_tilesizx': 2039840, '_menu_first_row_y': 77276, '_menu_row_height': 77312, '_menu_plain_row_height': 77324, '_menu_on_caption': 3311, '_menu_off_caption': 3315}
FUNCTIONS = {'draw_menu_text_': 231123, 'rotatesprite_': 356737, 'strlen_': 394113, 'small_text_return_': 231117}
EXTERNAL_CODE = {}
FIXED_CODE_BASE = None
FIXUPS = [
    [1, 0, 4, 9, False, [1, 2], [0, 1], 0, None, 744],
    [1, 4, 4, 9, False, [1, 2], [0, 1], 0, None, 1416],
    [1, 8, 4, 9, False, [1, 2], [0, 1], 0, None, 1126],
    [1, 12, 4, 9, False, [1, 2], [0, 1], 0, None, 901],
    [1, 16, 4, 9, False, [1, 2], [0, 1], 0, None, 901],
    [1, 20, 4, 9, False, [1, 2], [0, 1], 0, None, 978],
    [1, 24, 4, 9, False, [1, 2], [0, 1], 0, None, 1078],
    [1, 95, 4, 9, False, [1, 2], [2, 1], 0, '_presentation_height', 0],
    [1, 103, 4, 9, False, [1, 2], [2, 2], 0, '_presentation_width', 0],
    [1, 141, 4, 9, True, [1, 2], [2, 3], 0, 'rotatesprite_', 0],
    [1, 170, 4, 9, False, [1, 2], [2, 4], 0, '_options_entries', 0],
    [1, 188, 4, 9, False, [1, 2], [2, 5], 0, '_difficulty_entries', 0],
    [1, 203, 4, 9, False, [1, 2], [2, 6], 0, '_demo_entries', 0],
    [1, 218, 4, 9, False, [1, 2], [2, 7], 0, '_help_entries', 0],
    [1, 233, 4, 9, False, [1, 2], [2, 8], 0, '_confirm_entries', 0],
    [1, 248, 4, 9, False, [1, 2], [2, 9], 0, '_controller_entries', 0],
    [1, 256, 4, 9, False, [1, 2], [2, 10], 0, '_mouse_entries', 0],
    [1, 264, 4, 9, False, [1, 2], [2, 11], 0, '_mouse_button_entries', 0],
    [1, 277, 4, 9, False, [1, 2], [2, 1], 0, '_presentation_height', 0],
    [1, 285, 4, 9, False, [1, 2], [2, 2], 0, '_presentation_width', 0],
    [1, 321, 4, 9, True, [1, 2], [2, 3], 0, 'rotatesprite_', 0],
    [1, 365, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 0],
    [1, 382, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 0],
    [1, 430, 4, 9, False, [1, 2], [2, 13], 0, '_audio_entries', 0],
    [1, 438, 4, 9, False, [1, 2], [2, 14], 0, '_limits_entries', 0],
    [1, 453, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 4],
    [1, 462, 4, 9, False, [1, 2], [2, 15], 0, '_help_extra_entries', 0],
    [1, 470, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 4],
    [1, 502, 4, 9, False, [1, 2], [2, 16], 0, '_key_confirm_entries', 0],
    [1, 509, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 4],
    [1, 538, 4, 9, False, [1, 2], [2, 17], 0, '_menu_first_row_y', 0],
    [1, 620, 4, 9, False, [1, 2], [2, 18], 0, '_editing_save_slot_name', 0],
    [1, 639, 4, 9, False, [1, 2], [2, 19], 0, '_menu_color_frame', 0],
    [1, 647, 4, 9, False, [1, 2], [2, 1], 0, '_presentation_height', 0],
    [1, 654, 4, 9, False, [1, 2], [2, 2], 0, '_presentation_width', 0],
    [1, 698, 4, 9, True, [1, 2], [2, 3], 0, 'rotatesprite_', 0],
    [1, 740, 4, 9, False, [1, 2], [0, 1], 0, None, 0],
    [1, 787, 4, 9, True, [1, 2], [2, 20], 0, 'draw_menu_text_', 0],
    [1, 799, 4, 9, True, [1, 2], [2, 21], 0, 'strlen_', 0],
    [1, 816, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 844, 4, 9, True, [1, 2], [2, 20], 0, 'draw_menu_text_', 0],
    [1, 865, 4, 9, False, [1, 2], [2, 23], 0, '_menu_plain_row_height', 0],
    [1, 881, 4, 9, False, [1, 2], [2, 24], 0, '_pause_entries', 0],
    [1, 904, 4, 9, True, [1, 2], [2, 21], 0, 'strlen_', 0],
    [1, 937, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 985, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 1020, 4, 9, True, [1, 2], [2, 20], 0, 'draw_menu_text_', 0],
    [1, 1041, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 0],
    [1, 1081, 4, 9, True, [1, 2], [2, 21], 0, 'strlen_', 0],
    [1, 1099, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 1113, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 1129, 4, 9, True, [1, 2], [2, 21], 0, 'strlen_', 0],
    [1, 1149, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 1192, 4, 9, True, [1, 2], [2, 20], 0, 'draw_menu_text_', 0],
    [1, 1218, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 0],
    [1, 1225, 4, 9, False, [1, 2], [2, 25], 0, '_tilesizx', 4332],
    [1, 1236, 4, 9, False, [1, 2], [2, 1], 0, '_presentation_height', 0],
    [1, 1243, 4, 9, False, [1, 2], [2, 2], 0, '_presentation_width', 0],
    [1, 1282, 4, 9, True, [1, 2], [2, 3], 0, 'rotatesprite_', 0],
    [1, 1306, 4, 9, False, [1, 2], [2, 25], 0, '_tilesizx', 4332],
    [1, 1327, 4, 9, False, [1, 2], [2, 1], 0, '_presentation_height', 0],
    [1, 1334, 4, 9, False, [1, 2], [2, 2], 0, '_presentation_width', 0],
    [1, 1377, 4, 9, True, [1, 2], [2, 3], 0, 'rotatesprite_', 0],
    [1, 1407, 4, 9, False, [1, 2], [2, 12], 0, '_menu_row_height', 0],
    [1, 1431, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 1466, 4, 9, True, [1, 2], [2, 20], 0, 'draw_menu_text_', 0],
    [1, 1483, 4, 9, False, [1, 2], [2, 26], 0, '_menu_on_caption', 0],
    [1, 1490, 4, 9, False, [1, 2], [2, 27], 0, '_menu_off_caption', 0],
    [1, 1520, 4, 9, True, [1, 2], [2, 21], 0, 'strlen_', 0],
    [1, 1528, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 1561, 4, 9, False, [1, 2], [2, 22], 0, '_small_text_character_widths', 0],
    [1, 1575, 4, 9, True, [1, 2], [2, 20], 0, 'draw_menu_text_', 0],
]
TABLE_TARGETS = (744, 1416, 1126, 901, 901, 978, 1078)
BINDING_COUNTS = (48, 8, 16)

def verify_context(blob):
    return guarded.verify_context(blob,sys.modules[__name__])

def bind_section(blob,symbol,address=None,code_bindings=None):
    return guarded.bind_section(blob,symbol,address,code_bindings,sys.modules[__name__])

def verified_context_tables(blob,rows):
    return guarded.verified_context_tables(blob,rows,sys.modules[__name__])
