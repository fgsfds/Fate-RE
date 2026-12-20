"""Bind the whole player initialization function and its Watcom palette switch."""
from bind_melee_group import bind_switch_group
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

BASE, SIZE, PREFIX = 0x2e133, 541, 28
DATA = {name: DATA_OFFSETS[name] for name in (
    '_board_player_sprites', '_board_player_sprite', '_board_player_sector',
    '_board_player_angle', '_board_player_x', '_board_player_y', '_board_player_z',
    '_board_player_positions', '_board_sprite_visibility', '_board_player_palette')}
CALLS = {name: FUNCTION_ADDRESSES[name] for name in ('insertsprite_', 'makepalookup_')}


def bind(blob, loaded=False, base=BASE):
    return bind_switch_group(blob, base=base, loaded=loaded, symbol='initialize_board_entry_',
                             prefix_size=PREFIX, data_targets=DATA, call_targets=CALLS)
