"""Pinned Watcom context, binding namespaces and selected original placements."""
import sys
import guarded_switch_sections as guarded

PUBLIC = 'prompt_video_mode_'
PREFIX = 24
SECTIONS = (
    ('video_prompt_36d0a_', 24, 68, 224522),
    ('video_prompt_36d38_', 74, 87, 224568),
    ('video_prompt_36d75_', 143, 148, 224629),
    ('video_prompt_36d7e_', 152, 159, 224638),
    ('video_prompt_36d91_', 167, 172, 224657),
    ('video_prompt_36d9a_', 180, 187, 224666),
    ('video_prompt_36da1_', 191, 218, 224673),
    ('video_prompt_36dbc_', 228, 230, 224700),
    ('video_prompt_36dc0_', 232, 235, 224704),
    ('video_prompt_36dfc_', 278, 295, 224764),
    ('video_prompt_36e22_', 316, 359, 224802),
    ('video_prompt_36e55_', 367, 417, 224853),
    ('video_prompt_36e8e_', 424, 450, 224910),
    ('video_prompt_36ead_', 455, 496, 224941),
    ('video_prompt_36ed6_', 496, 499, 224982),
    ('video_prompt_36f05_', 541, 610, 225029),
    ('video_prompt_36f59_', 625, 651, 225113),
)
GROUP_SIZE = 651
CONTEXT_SHA256 = '5d890155ce5db1cf88ff5b97dd27abd9924a5b5ebb0ebd1cc217b1941aa28f44'
EXTERNALS = (None, '_video_mode_default', '_chain_resolution_indices', '_chain_mode_widths', '_chain_mode_heights', '_resolution_count', '_vesa_resolution_indices', '_vesa_mode_heights', '_vesa_mode_widths', '_selected_resolution', '_text_width', '_text_height', 'set_background_color_', 'set_text_color_', '_text_mode', '_video_mode_names', '_video_resolution_header', 'print_video_text_at_', '_video_resolution_blank', '_video_resolution_row', 'get_text_color_', '_video_resolution_footer')
FLAT_GROUPS = [2]
DATA = {'_chain_resolution_indices': 77140, '_chain_mode_widths': 77128, '_chain_mode_heights': 77134, '_vesa_resolution_indices': 77160, '_vesa_mode_widths': 77152, '_vesa_mode_heights': 77156, '_resolution_count': 1523030, '_selected_resolution': 1523028, '_text_mode': 77168, '_text_width': 77172, '_text_height': 77176, '_video_mode_names': 77104, '_video_resolution_header': 2531, '_video_resolution_blank': 2539, '_video_resolution_row': 2557, '_video_resolution_footer': 2573}
FUNCTIONS = {'set_background_color_': 455103, 'set_text_color_': 455261, 'get_text_color_': 455212, 'print_video_text_at_': 224014}
EXTERNAL_CODE = {'_video_mode_default': 158026}
FIXED_CODE_BASE = 224498
FIXUPS = [
    [1, 0, 4, 9, False, [1, 2], [0, 1], 0, None, 87],
    [1, 4, 4, 9, False, [1, 2], [0, 1], 0, None, 124],
    [1, 8, 4, 9, False, [1, 2], [0, 1], 0, None, 161],
    [1, 12, 4, 9, False, [1, 2], [0, 1], 0, None, 161],
    [1, 16, 4, 9, False, [1, 2], [0, 1], 0, None, 161],
    [1, 20, 4, 9, False, [1, 2], [0, 1], 0, None, 161],
    [1, 37, 4, 9, False, [1, 2], [2, 1], 0, '_video_mode_default', 0],
    [1, 46, 4, 9, False, [1, 2], [2, 1], 0, '_video_mode_default', 4],
    [1, 56, 4, 9, False, [1, 2], [2, 1], 0, '_video_mode_default', 6],
    [1, 83, 4, 9, False, [1, 2], [0, 1], 0, None, 0],
    [1, 88, 4, 9, False, [1, 2], [2, 2], 0, '_chain_resolution_indices', 0],
    [1, 93, 4, 9, False, [1, 2], [2, 3], 0, '_chain_mode_widths', 0],
    [1, 98, 4, 9, False, [1, 2], [2, 4], 0, '_chain_mode_heights', 0],
    [1, 118, 4, 9, False, [1, 2], [2, 5], 0, '_resolution_count', 0],
    [1, 125, 4, 9, False, [1, 2], [2, 6], 0, '_vesa_resolution_indices', 0],
    [1, 130, 4, 9, False, [1, 2], [2, 7], 0, '_vesa_mode_heights', 0],
    [1, 135, 4, 9, False, [1, 2], [2, 8], 0, '_vesa_mode_widths', 0],
    [1, 155, 4, 9, False, [1, 2], [2, 5], 0, '_resolution_count', 0],
    [1, 183, 4, 9, False, [1, 2], [2, 5], 0, '_resolution_count', 0],
    [1, 193, 4, 9, False, [1, 2], [2, 9], 0, '_selected_resolution', 0],
    [1, 200, 4, 9, False, [1, 2], [2, 5], 0, '_resolution_count', 0],
    [1, 214, 4, 9, False, [1, 2], [2, 9], 0, '_selected_resolution', 0],
    [1, 224, 4, 9, False, [1, 2], [2, 10], 0, '_text_width', 0],
    [1, 271, 4, 9, False, [1, 2], [2, 11], 0, '_text_height', 0],
    [1, 283, 4, 9, False, [1, 2], [2, 9], 0, '_selected_resolution', 0],
    [1, 291, 4, 9, False, [1, 2], [2, 5], 0, '_resolution_count', 0],
    [1, 300, 4, 9, False, [1, 2], [2, 9], 0, '_selected_resolution', 0],
    [1, 343, 4, 9, True, [1, 2], [2, 12], 0, 'set_background_color_', 0],
    [1, 350, 4, 9, True, [1, 2], [2, 13], 0, 'set_text_color_', 0],
    [1, 355, 4, 9, False, [1, 2], [2, 14], 0, '_text_mode', 0],
    [1, 362, 4, 9, False, [1, 2], [2, 15], 0, '_video_mode_names', 0],
    [1, 368, 4, 9, False, [1, 2], [2, 16], 0, '_video_resolution_header', 0],
    [1, 377, 4, 9, True, [1, 2], [2, 17], 0, 'print_video_text_at_', 0],
    [1, 390, 4, 9, True, [1, 2], [2, 12], 0, 'set_background_color_', 0],
    [1, 413, 4, 9, True, [1, 2], [2, 13], 0, 'set_text_color_', 0],
    [1, 427, 4, 9, False, [1, 2], [2, 5], 0, '_resolution_count', 0],
    [1, 434, 4, 9, False, [1, 2], [2, 18], 0, '_video_resolution_blank', 0],
    [1, 443, 4, 9, True, [1, 2], [2, 17], 0, 'print_video_text_at_', 0],
    [1, 458, 4, 9, False, [1, 2], [2, 9], 0, '_selected_resolution', 0],
    [1, 482, 4, 9, True, [1, 2], [2, 12], 0, 'set_background_color_', 0],
    [1, 492, 4, 9, True, [1, 2], [2, 13], 0, 'set_text_color_', 0],
    [1, 542, 4, 9, False, [1, 2], [2, 19], 0, '_video_resolution_row', 0],
    [1, 551, 4, 9, True, [1, 2], [2, 17], 0, 'print_video_text_at_', 0],
    [1, 559, 4, 9, True, [1, 2], [2, 20], 0, 'get_text_color_', 0],
    [1, 575, 4, 9, True, [1, 2], [2, 12], 0, 'set_background_color_', 0],
    [1, 598, 4, 9, True, [1, 2], [2, 13], 0, 'set_text_color_', 0],
    [1, 626, 4, 9, False, [1, 2], [2, 21], 0, '_video_resolution_footer', 0],
    [1, 635, 4, 9, True, [1, 2], [2, 17], 0, 'print_video_text_at_', 0],
]
TABLE_TARGETS = (87, 124, 161, 161, 161, 161)
BINDING_COUNTS = (25, 10, 13)

def verify_context(blob):
    return guarded.verify_context(blob,sys.modules[__name__])

def bind_section(blob,symbol,address=None,code_bindings=None):
    return guarded.bind_section(blob,symbol,address,code_bindings,sys.modules[__name__])

def verified_context_tables(blob,rows):
    return guarded.verified_context_tables(blob,rows,sys.modules[__name__])
