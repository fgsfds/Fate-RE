/* Link-only stand-ins for Fate state and unlinked behaviors. */
short actor_sprite_index[501], actor_sector[501], actor_action[501];
short actor_tiles[501][9];
long actor_x[501], actor_y[501], actor_last_frame_clock[501], actor_frame_counter[501];
long actor_z_offset[501];
unsigned char actor_kind[501], actor_mode[501], previous_mode[501], actor_profile[501];
unsigned char actor_sequence_initial[501], actor_engaged[501];
unsigned char actor_has_fired[501], actor_projectile_type[501], actor_recovery_counter[501];
short advance_clock, defer_mode_change, force_attack_frame, actor_target;
short player_sector, player_angle, player_hit_timer;
long actor_clock, target_distance, ticks_per_step, player_x, player_y, player_z;
long player_horizon, player_hit_x, player_hit_y;
void update_actor_common(int actor) {}
void play_sound(int id, long x, long y, int count) {}
void adjust_status_value(int value) {}
void route_actor_toward_target(int actor, long x, long y, int sector) {}
void activate_sprite_at_position(int slot, long x, long y, long z, int speed, int type) {}
void move_actor(int actor, long x, long y, int sector, long tx, long ty) {}
void profile_one_mode_three(int actor, int tile) {}
void profile_one_mode_four(int actor, int tile) {}
void profile_one_mode_five(int actor, int tile) {}
void profile_one_mode_six(int actor, int tile) {}
void profile_two_mode_one(int actor, int tile) {}
void profile_two_mode_two(int actor, int flags, long x, long y, long z, int sector, int tile) {}
void profile_two_mode_three(int actor, int tile) {}
void profile_two_mode_four(int actor, int tile) {}
void profile_two_mode_five(int actor, int tile) {}
