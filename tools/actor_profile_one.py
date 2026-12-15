"""Byte-identical spans of the complete profile-one movement function."""

PUBLIC = 'profile_one_mode_one_'
BASE = 0x15411
SIZE = 2550
COMPILED_SIZE = 2546

# Name, original routine offset, compiler offset, size. Preserve branch bytes.
# Relative calls use the original compiler FIXUPP at their final placement.
SPANS = (
    ('entry', 0x000, 0x000, 35),
    ('reaction_gate', 0x029, 0x029, 32),
    ('reaction', 0x04f, 0x04f, 162),
    ('distance', 0x0f6, 0x0f6, 136),
    ('distance_store', 0x193, 0x191, 4),
    ('angle_wrap', 0x19d, 0x199, 39),
    ('close_attack_range', 0x1c4, 0x1c0, 17),
    ('attack_age', 0x1d5, 0x1d1, 23),
    ('force_attack_gate', 0x1ec, 0x1e8, 12),
    ('impact', 0x212, 0x20e, 238),
    ('last_walk_step', 0x3ac, 0x3aa, 17),
    ('walk_position', 0x3c4, 0x3bb, 76),
    ('walk_clip', 0x415, 0x413, 73),
    ('walk_floor', 0x480, 0x47e, 87),
    ('walk_short_cycle_range', 0x4eb, 0x4e9, 20),
    ('strike_age', 0x4ff, 0x4fd, 22),
    ('strike_tick', 0x51b, 0x519, 20),
    ('swing_age', 0x566, 0x564, 26),
    ('swing_tick', 0x586, 0x584, 20),
    ('swing_compare_and_return', 0x5ac, 0x5aa, 4),
    ('choose_action', 0x5b0, 0x5ae, 263),
    ('sidestep_age', 0x6bd, 0x6bb, 22),
    ('sidestep_branch_greater_equal', 0x6b7, 0x6b5, 6),
    ('ticks_per_step_load', 0x6ee, 0x6ec, 6),
    ('sidestep_direction', 0x705, 0x703, 24),
    ('sidestep_position', 0x72a, 0x728, 76),
    ('sidestep_stack_address', 0x77a, 0x778, 4),
    ('sidestep_clip', 0x787, 0x785, 208),
    ('pursue', 0x86b, 0x869, 56),
    ('attack_distance_gate', 0x8a9, 0x8a7, 10),
    ('attack_height', 0x8b9, 0x8b7, 32),
    ('attack_roll', 0x8df, 0x8dd, 13),
    ('grab', 0x8f6, 0x8f2, 39),
    ('grab_sprite_tile_store', 0x91d, 0x91b, 7),
    ('strikes', 0x926, 0x922, 208),
)


def placements():
    for name, offset, start, size in SPANS:
        yield f'profile_one_{name}_', BASE + offset, size, PUBLIC, start
