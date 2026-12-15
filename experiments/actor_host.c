/* Link-only stand-ins for Fate state and unlinked behaviors. */
short actor_sprite_index[501], actor_sector[501], actor_action[501];
short actor_tiles[501][9], profile_two_action[501];
long profile_two_last_frame_clock[501], profile_two_frame_counter[501];
long actor_x[501], actor_y[501], actor_last_frame_clock[501], actor_frame_counter[501];
long actor_z_offset[501];
unsigned char actor_kind[501], actor_mode[501], previous_mode[501], actor_profile[501];
unsigned char actor_sequence_initial[501], actor_engaged[501];
unsigned char actor_has_fired[501], actor_projectile_type[501], actor_recovery_counter[501];
#ifdef PATROL_CONTROL
short defer_mode_change, force_attack_frame, actor_target;
unsigned char actor_visibility_timer[501];
short startup_actor_waypoints[501][2];
long actor_destinations[501][4];
#else
short advance_clock, defer_mode_change, force_attack_frame, actor_target;
#endif
short player_sector, player_angle, player_hit_timer;
long actor_clock, target_distance, ticks_per_step, player_x, player_y, player_z;
long player_horizon, player_hit_x, player_hit_y;
void update_actor_common(int actor) {}
void play_sound(int id, long x, long y, int count) {}
void adjust_status_value(int value) {}
void route_actor_toward_target(int actor, long x, long y, int sector) {}
void activate_sprite_at_position(int slot, long x, long y, long z, int speed, int type) {}
#ifndef PATROL_CONTROL
void move_actor(int actor, long x, long y, int sector, long tx, long ty) {}
void profile_one_mode_three(int actor, int tile) {}
void profile_one_mode_four(int actor, int tile) {}
void profile_one_mode_five(int actor, int tile) {}
void profile_one_mode_six(int actor, int tile) {}
void profile_two_mode_three(int actor, int tile) {}
void profile_two_mode_four(int actor, int tile) {}
void profile_two_mode_five(int actor, int tile) {}
#endif
