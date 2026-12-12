"""Bind the sprite-view tile keys, local jump targets and adjoining function."""
from bind_melee_group import bind_switch_group
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

BASE, SIZE = 0x2a1ef, 895
DATA = {name: DATA_OFFSETS[name] for name in (
    '_tsprite', '_picanm', '_frame_status_mask', '_sprite_old_positions',
    '_processed_frame_count', '_smoothratio', '_sector', '_spritesortcnt')}
FUNCTIONS = {'getangle_': FUNCTION_ADDRESSES['getangle_']}


def bind(blob, *, loaded=False, base=BASE):
    return bind_switch_group(blob, base=base, loaded=loaded, symbol='update_sprite_view_',
                             prefix_size=316, word_keys=52, data_targets=DATA,
                             call_targets=FUNCTIONS)
