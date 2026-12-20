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


# Object name, complete CODE length, unbound CODE digest, symbolic record digest.
# The independent link only needs the default public.
CONTEXTS = {
    PUBLIC: ('act1m1', COMPILED_SIZE,
        '41d68ce5027b1158c196d99bf00f45b0bec068bb52307612caec3642a2296279',
        'fdceb816fbaa0811e185a206e7d48afbd589f4ce98b826cd2e3b6b4fd139031f'),
    'profile_one_turn_': ('act1turn', 2550,
        '91f6a274b6e8372803e8b794902a8ffaa076cef37d250e614bf8136ea7857c88',
        '75ca102378dd79905f2663a38141c6c93909a091097723e075454c8b3c55711f'),
    'profile_one_timing_': ('act1time', 2561,
        '0212ad164a8506bb102d63957d3114cddf0228d7acb4ffc0c889fa1c3f00e9a8',
        'f6058e26c28f7e64ddaef91b5cdaecf3aea1513d563929977add26d8dec16506'),
    'profile_one_tiles_': ('act1tile', 2563,
        '97701f48b2f66ee54b011593695ccccf3e14cc98da02093d1a420810b335d4a5',
        '8a8abc77d23a020a9acc88023947376d1f734d84426fd34865fc1977b41971cd'),
    'profile_one_strafe_': ('act1strf', 2566,
        '4c85a936fcd201e1575c6a0fdbffb98ffa6e3979063bee7ddd8ecba6066c18ce',
        '97a36db06092c1c2437b7a9c540bd7a09ba20755fdd3b701ca9a42cd5b8986a4'),
}

# Source pass, name, routine offset, compiler offset, size.
CLOSE_SPANS = (
    ('profile_one_turn_', 'skip_locked', 0x023, 0x023, 6),
    ('profile_one_turn_', 'test_reaction', 0x049, 0x049, 6),
    ('profile_one_turn_', 'reaction_exit', 0x0f1, 0x0f1, 5),
    ('profile_one_timing_', 'face_player', 0x17e, 0x17e, 21),
    ('profile_one_turn_', 'check_wrap', 0x197, 0x19b, 6),
    ('profile_one_tiles_', 'force_reset', 0x1f8, 0x1f8, 21),
    ('profile_one_turn_', 'jump_reset', 0x20d, 0x211, 5),
    ('profile_one_tiles_', 'walk_range', 0x300, 0x307, 36),
    ('profile_one_strafe_', 'walk_delay', 0x324, 0x328, 6),
    ('profile_one_timing_', 'long_age', 0x32a, 0x33b, 17),
    ('profile_one_strafe_', 'long_tick', 0x33b, 0x33f, 54),
    ('profile_one_timing_', 'short_age', 0x371, 0x381, 17),
    ('profile_one_strafe_', 'short_tick', 0x382, 0x386, 42),
    ('profile_one_tiles_', 'walk_speed', 0x3bd, 0x3c2, 7),
    ('profile_one_tiles_', 'walk_vector', 0x410, 0x415, 5),
    ('profile_one_timing_', 'walk_checks', 0x45e, 0x469, 34),
    ('profile_one_timing_', 'walk_sector_exit', 0x4d7, 0x4e2, 20),
    ('profile_one_timing_', 'strike_wait', 0x515, 0x520, 6),
    ('profile_one_timing_', 'strike_next', 0x52f, 0x53a, 41),
    ('profile_one_tiles_', 'swing_range', 0x558, 0x55f, 14),
    ('profile_one_timing_', 'swing_wait', 0x580, 0x58b, 6),
    ('profile_one_timing_', 'swing_next', 0x59a, 0x5a5, 18),
    ('profile_one_strafe_', 'strafe_angle', 0x6d3, 0x6cd, 27),
    ('profile_one_strafe_', 'strafe_dx', 0x6f4, 0x6ee, 17),
    ('profile_one_turn_', 'strafe_dest', 0x776, 0x781, 4),
    ('profile_one_strafe_', 'strafe_vector', 0x77e, 0x783, 9),
    ('profile_one_timing_', 'pursue_begin', 0x857, 0x862, 20),
    ('profile_one_timing_', 'skip_attack', 0x8a3, 0x8ae, 6),
    ('profile_one_timing_', 'far_attack', 0x8b3, 0x8be, 6),
    ('profile_one_timing_', 'high_attack', 0x8d9, 0x8e4, 6),
    ('profile_one_strafe_', 'grab_roll', 0x8ec, 0x8fc, 10),
    ('profile_one_timing_', 'clear_attack', 0x924, 0x92f, 2),
)


def placements():
    for name, offset, start, size in SPANS:
        yield f'profile_one_{name}_', BASE + offset, size, PUBLIC, start
    for public, name, offset, start, size in CLOSE_SPANS:
        yield f'profile_one_{name}_', BASE + offset, size, public, start
