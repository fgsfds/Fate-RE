"""Bind the complete resolution prompt, including its CODE constants."""
from bind_melee_group import bind_switch_group
from bind_apply_video import DATA as MENU_DATA
from verify_c_leaf import FUNCTION_ADDRESSES

BASE, SIZE, PREFIX = 0x36cf2, 641, 24
DEFAULT = 0x2694a
DATA = {
    **MENU_DATA,
    '_video_resolution_header': 0x9e3,
    '_video_resolution_blank': 0x9eb,
    '_video_resolution_row': 0x9fd,
    '_video_resolution_footer': 0xa0d,
}


def bind(blob, loaded=False, base=BASE):
    code, data, refs, calls = bind_switch_group(
        blob, base=base, loaded=loaded, symbol='prompt_video_mode_', prefix_size=PREFIX,
        data_targets=DATA, call_targets=FUNCTION_ADDRESSES,
        external_code={'_video_mode_default': (DEFAULT, (0, 4, 6))})
    if (len(code), len(data), len(refs), len(calls)) != (SIZE, 25, 10, 13):
        raise ValueError('Resolution prompt size or fixup counts differ')
    return code, data, refs, calls
