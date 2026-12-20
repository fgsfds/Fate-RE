"""Compiler contexts for the menu renderer and its shared text return.

Offsets are relative to the renderer public. Keep the previous C placements.
All six passes use the same input layout. A private object can have a larger
local frame, so only matching loads, stores and control transfers are placed.
"""
BASE, SIZE = 0x38aa4, 28
ENTRY, LENGTH = BASE + SIZE, 1532
OWNER = 'mnswitch'
# Watcom folds the last return into the preceding small-text epilogue.
# Recompile its real neighbors to keep the jump distance and table alignment.
PRECEDING = {
    'mnreturn': (
        ('draw_small_tile_text_', 0),
        ('draw_menu_text_', 223),
        ('request_menu_redraw_', 524),
        ('draw_intro_screen_', 532),
        ('draw_animated_intro_', 739),
        ('show_intro_', 1058),
    ),
}
TABLE_OFFSETS = {'mnreturn': 1200}
PUBLICS = {
    'mnreturn': ('menu_shared_return_', 1532,
               '26371823b8f5f8264696eb615b85dd73fbfe5201ac5ab1709cece8c99705113c'),
    'mnfocus': ('menu_focus_rows_', 1707,
               '86d48deb323d7fc91ba35d7385f7b3b4ad77ee383ef95e5524ce02c68373d753'),
    'mnswitch': ('menu_row_switch_', 1532,
               '405972ab8dff9c8533eaf2e44094f8aac838aa10a2f94b85477c085ba48ab69e'),
    'mnbar': ('menu_slider_rows_', 1564,
               '95a44f2c7ec088ea2f61c2cf83417e52e3d0a0459620261476d0420482ec5899'),
    'mnlabel': ('menu_toggle_rows_', 1548,
               '1b54a805eee5f045961de83052887c4fcc80daf6200788188a840d2ad2e15532'),
    'mnloop': ('menu_row_loop_', 1537,
               '32aa631920291dec7f0fa402393cf749ab3966b56f8eb1272cc8a41e6e4bccf2'),
}
PREFIXES = {
    'menu_shared_return_': '7999e2faacf9c76eed81865f959fb37d5541af7ee236920f9abaf26c8e0b1c49',
    'menu_focus_rows_': '3e67ccc2cce09fe3058cfe1301eaad74530aec10e98ee8e11cc74765cfe17776',
    'menu_row_switch_': '9385834049892e83270268172f1ca3f50a42d4bd7a8c3858e266a55725911c54',
    'menu_slider_rows_': '7b6dc92e580f668d536ebbb282b7b076ef1a19fb4ad91cac9a15042138e5c4cc',
    'menu_toggle_rows_': 'c88a7e94dcffe6965ae5523c2a3b505409f44773c19001003f15d9d5d6f58b3d',
    'menu_row_loop_': '33e77272d51b5fe76328beaf53d8d82e3a3eec25f823452b72bcea6735f3f038',
}
RECORDS = {
    'menu_shared_return_': '7e763148ce856953ee84e317490f8b9dd8e5f36c21117d3544ec95831a70b536',
    'menu_focus_rows_': '8a5b1c4754bffa886f4ed22f2d0313c8eb1411978fde0694b464a65de7247420',
    'menu_row_switch_': '7e23eca8be02cb9004ff5236579e603f7d5b0193d6b03b53b7f097c7c7ed1cc6',
    'menu_slider_rows_': 'f29f61345cd1c7e7d40a2447b721878f7af57a559f6b0e7762b0ebd47ee6fd31',
    'menu_toggle_rows_': 'ef1835e1a05973727aee2106af040544642701ba8fff17abcd4c35cf4bcc8308',
    'menu_row_loop_': '7eb2b7d8ac3bd7aa45a3292a9c058fb2936c74d5f070380446b4c98c9cfa5647',
}

# (destination, compiler offset, bytes). The row-vector load in the slider
# pass also supplies the identical lookup for the initial vertical position.
# The switch pass computes the same scaled row index in the height prepass.
RUNS = {
    'mnreturn': (
        (0x003, 0x003, 3), (0x180, 0x180, 2), (0x18f, 0x18f, 2),
        (0x235, 0x234, 2), (0x237, 0x239, 13), (0x24c, 0x24e, 2),
        (0x255, 0x257, 2), (0x298, 0x29a, 2), (0x29e, 0x2a0, 16),
        (0x33d, 0x33d, 3), (0x342, 0x342, 9), (0x358, 0x358, 5),
        (0x35d, 0x368, 2), (0x398, 0x396, 2), (0x3b7, 0x3b3, 4),
        (0x3cf, 0x3cb, 4), (0x3d7, 0x3d3, 2), (0x3f5, 0x40c, 4),
        (0x5f4, 0x5f4, 8),
    ),
    'mnswitch': (
        (0x11b, 0x11f, 2), (0x161, 0x165, 4), (0x170, 0x174, 2),
        (0x174, 0x178, 2), (0x187, 0x18b, 2), (0x1a0, 0x1a4, 2),
        (0x1bc, 0x1c0, 2), (0x1d2, 0x1d6, 2), (0x1db, 0x1df, 6),
        (0x222, 0x226, 4), (0x22a, 0x22a, 4), (0x231, 0x12a, 2),
        (0x274, 0x274, 3), (0x2ae, 0x2ae, 8), (0x317, 0x319, 4),
        (0x340, 0x340, 2), (0x351, 0x351, 7), (0x3a5, 0x3a5, 2),
        (0x3bb, 0x3bb, 7), (0x3c5, 0x3c5, 4), (0x3da, 0x3da, 2),
    ),
    'mnbar': (
        (0x176, 0x232, 4), (0x207, 0x232, 4), (0x20e, 0x239, 2),
        (0x220, 0x228, 2), (0x2d5, 0x2dd, 4), (0x326, 0x332, 2),
        (0x339, 0x345, 2), (0x33b, 0x34c, 2), (0x36a, 0x376, 4),
        (0x410, 0x41e, 4), (0x420, 0x428, 4), (0x47f, 0x48f, 4),
        (0x488, 0x498, 3), (0x4e4, 0x4f4, 4),
    ),
    'mnfocus': (
        (0x1d9, 0x1fb, 2), (0x1e1, 0x202, 4), (0x1ea, 0x20b, 5),
        (0x1f3, 0x214, 8), (0x203, 0x224, 4), (0x20b, 0x22c, 3),
        (0x210, 0x231, 5), (0x21b, 0x23c, 5), (0x226, 0x24b, 4),
        (0x22e, 0x253, 3), (0x233, 0x258, 2), (0x371, 0x3b2, 25),
        (0x38c, 0x3cd, 6), (0x39a, 0x3db, 4), (0x3a2, 0x3e3, 2),
        (0x438, 0x4a9, 7), (0x54c, 0x5ee, 4), (0x560, 0x604, 4),
        (0x566, 0x60a, 4), (0x5e8, 0x696, 6),
    ),
    'mnloop': (
        (0x1e5, 0x1e9, 5), (0x215, 0x219, 6), (0x3b2, 0x3b6, 5),
        (0x3e7, 0x3eb, 5), (0x5ee, 0x5f2, 6),
    ),
    'mnlabel': (
        (0x56c, 0x57d, 5), (0x573, 0x584, 5),
    ),
}


def placements():
    for unit, runs in RUNS.items():
        for start, source, size in runs:
            yield f'menu_render_{start:03x}_', unit, start, source, size

def bind(blob):
    """Use all seven original case offsets directly from a single object."""
    from switch_context import bind_prefix
    return bind_prefix(blob, PUBLICS[OWNER][0], BASE, SIZE)


def alignment(blob):
    """Watcom aligns the next table following show_intro in the grouped pass."""
    from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, parsed_leaf_object
    bind_leaf_details(blob, PUBLICS['mnreturn'][0], DATA_OFFSETS, address=ENTRY,
                      functions=FUNCTION_ADDRESSES, code_bindings={})
    segments, _, _, _, records = parsed_leaf_object(blob)
    stop = TABLE_OFFSETS['mnreturn']
    if any(r.segment == 1 and r.offset < stop and r.offset + r.width > stop - 2 for r in records):
        raise ValueError('Relocation overlaps menu alignment')
    return segments[1]['data'][stop - 2:stop], {}, {}, {}
