"""Map four complete player movement functions onto the shared caller frame."""

ENTRY, LENGTH, OWNER = 0x2b3ed, 0x480, 'pmotion'

# A private spill and the order of pushes move the Z pointer and the
# player load. Keep the previous C in both windows. The actual frame
# and the already complete keyboard turn phase also stay in place.
RETAIN = {
    'player_entry_0_': (0x000, 9),
    'deferred_clip_fields_z_base': (0x057, 5),
    'deferred_clip_fields_read_x': (0x05c, 6),
    'deferred_clip_fields_save_z': (0x065, 4),
    'player_entry_69_': (0x069, 5),
    'deferred_clip_fields_reload_z': (0x06e, 4),
    'player_geometry_282_': (0x282, 10),
    'player_geometry_28c_': (0x28c, 5),
    'player_geometry_field_291_': (0x291, 5),
    'prefix_tail_geometry_player': (0x296, 4),
    'player_turn_phase': (0x313, 200),
}

# Each tuple gives the object offset, length and unbound CODE hash.
PUBLICS = {
    'begin_player_move_': (0, 176,
        '8603370fd0ee209147d17415020785ec0255b0cc795febe06b7f50eea7f9dab4'),
    'move_player_axes_': (176, 450,
        'c35088877e1f9a36c76d9a5bf8dc9a63b6c64e6c56f06d3dcc5617d198c6d492'),
    'resolve_player_collision_': (626, 161,
        '149b0734fa40e0f60c1fda18cc57e1659c6932ae404ac5ea0b950b01628d0291'),
    'apply_player_look_': (787, 166,
        'f5c32142efacf0d1bb5715c8386a036b8fe24eb8064bf7a5e8f2955f50c11c6c'),
}
RECORDS = '0913f1b305ac6f9c6d46d0aebefe7fead366c72c6132e8c22f8900fb591adbe3'

DATA = {
    '_activation_sprites': 0x2040a0,
    '_entry_defer_mode_change': 0x709bc,
    '_entry_force_attack_frame': 0x6f87c,
    '_entry_hit_x': 0x7097c,
    '_entry_hit_y': 0x7093c,
    '_entry_inputs': 0x5ac8c,
    '_horizontal_active': 0x630ac,
    '_horizontal_angle': 0x6308c,
    '_horizontal_ceiling_hit': 0x770b4,
    '_horizontal_ceiling_z': 0x770a4,
    '_horizontal_flags': 0x2040ac,
    '_horizontal_floor_hit': 0x770b0,
    '_horizontal_floor_z': 0x770a8,
    '_horizontal_forward': 0x5ac8c,
    '_horizontal_player_sprite': 0x62f2c,
    '_horizontal_run_toggle': 0x203e,
    '_horizontal_sector': 0x5acfc,
    '_horizontal_sine': 0x2300a0,
    '_horizontal_strafe': 0x5ac8d,
    '_horizontal_x': 0x5ad9c,
    '_horizontal_y': 0x5ad5c,
    '_horizontal_z': 0x5ad1c,
    '_mouse_delta': 0x7def2,
    '_mouse_horizon': 0x62f8c,
    '_mouse_special_counter': 0x77118,
    '_mouse_special_flag': 0x6793d,
    '_mouse_status': 0x6319c,
}
FUNCTIONS = {
    'finish_player_motion_': 0x2c433,
    'horizontal_clip_': 0x5291f,
    'horizontal_get_range_': 0x562f9,
    'horizontal_move_listed_': 0x1351a,
    'horizontal_push_': 0x53edd,
    'resume_geometry_': 0x2b659,
}

# Destination and source offsets are relative to the original entry and
# the named compiler public respectively. Only the entry has a prologue.
RUNS = (
    ('player_input_and_defer_', 'begin_player_move_', 0x009, 0x3, 78),
    ('player_push_deferred_x_', 'begin_player_move_', 0x062, 0x5c, 3),
    ('player_commit_deferred_', 'begin_player_move_', 0x072, 0x6c, 64),
    ('player_axes_and_clip_', 'move_player_axes_', 0x0b2, 0x0, 449),
    ('player_collision_start_', 'resolve_player_collision_', 0x273, 0x0, 15),
    ('player_collision_range_', 'resolve_player_collision_', 0x29a, 0x27, 121),
    ('player_angle_and_horizon_', 'apply_player_look_', 0x3db, 0x0, 165),
)
