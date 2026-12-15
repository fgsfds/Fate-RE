/* Link-only state and callbacks outside the motion control. */
short projectile_count, projectile_list[512], projectile_selected_weapon, projectile_close_hit_tile;
struct event { short sprite; unsigned short flags; } sprite_events[101];
#ifndef SEQUENCE_CONTROL
const char player_projectile_overflow[] = "player";
const char actor_projectile_overflow[] = "actor";
const char sprite_event_overflow_text[] = "event";
void start_sequence(short slot) {}
#endif
void apply_projectile_hit(int target, int slot) {}
#ifndef BLAST_CONTROL
void apply_sprite_blast(long slot) {}
#endif
