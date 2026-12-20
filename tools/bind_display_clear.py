"""Bind the whole display clear, including its eight-way Watcom switch."""
from bind_melee_group import bind_switch_group
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

BASE, SIZE, PREFIX = 0x5d08a, 445, 32
DATA = {name: DATA_OFFSETS[name] for name in (
    '_qsetmode', '_stereofps', '_ooption0', '_screen', '_video_backend',
    '_display_page_bytes', '_frameplace', '_numpages', '_xdim', '_ydim')}
CALLS = {name: FUNCTION_ADDRESSES[name] for name in (
    'shared_graphics_epilogue_', 'setactivepage_', 'faketimerhandler_')}


def bind(blob, loaded=False, base=BASE):
    return bind_switch_group(blob, base=base, loaded=loaded, symbol='clearallviews_',
                             prefix_size=PREFIX, data_targets=DATA, call_targets=CALLS)
