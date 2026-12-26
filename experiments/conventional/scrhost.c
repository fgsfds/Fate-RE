/* Link-only stand-ins. Each missing callback has its own address so the
 * switch targets can be distinguished. No game state is loaded or run. */
#include "boardids.h"
#include "bsprite.h"
#include "bgeom.h"

signed char current_level, actor_enabled[ACTOR_SLOTS];
unsigned char actor_board[ACTOR_SLOTS], actor_kind[ACTOR_SLOTS], actor_mode[ACTOR_SLOTS];
short actor_sprite_index[ACTOR_SLOTS], actor_sector[ACTOR_SLOTS], saved_actor_lotag[ACTOR_SLOTS];
short sprite_actor_index[4096], inactive_actor_tiles[ACTOR_SLOTS];
ActorTileStore actor_tiles;
long actor_z_offset[ACTOR_SLOTS], sprite_old_positions[4096 * 3];
SavedActorPosition startup_saved_actor_positions[ACTOR_SLOTS];

short board_script_sprites[16], board5_actor_steps[ACTOR_SLOTS], board5_actors[4];
struct { long x, y; } board5_targets[4];
short board7_reset, board7_present, board7_previous_present, board7_trigger_sectors[8];
long board7_key_consumed;
short right_icon;
short trigger_count;
struct { short sprite, target; } sprite_events[512];

long randomseed;
short numsectors, headspritesect[1025], nextspritesect[4096], tilesizy[4096], sintable[2048];
sectortype sector[1024];
walltype wall[8192];
spritetype sprite[4096];
unsigned char show2dsprite[512];

short first_player, next_player[16], player_sector[16], player_angle[16], player_sprite[16];
long player_x[16], player_y[16], player_z[16];
short frame_previous_sector[16], frame_old_angle[16];
long frame_player_horizon[16], frame_player_height[16], board_state_62edc[16];
long frame_old_x[16], frame_old_y[16], frame_old_z[16], frame_old_horizon[16], frame_old_height[16];
short holding_sprite, held_sprite_type, held_sprite, map_x, map_scale_or_y;
short turnspritelist[4096], activation_sprite_count, turnspritecnt, activation_sprite_index[4096];
unsigned char activation_counter[16];
char board_filename[128], error_buffer[256], restore_actor_sector_error[128], error_newline[2];
char numbered_extension[8], custom_start_missing_numbered_board[64];
char default_start_missing_numbered_board[64], level_names[32][20];

long status_right_tenths[16], presentation_height, presentation_width;
short viewed_player, status_minimum_width;
char depleted_status_message[64], active_status_format[32];
char status_message_buffer[256], status_depletion_sound[16];

short projectile_count, projectile_list[4096], moving_sprite_count, active_sequence_count;
short float_sprite_count, float_sprite_list[512], close_hit_tile, displayed_weapon;
long ticks_per_step, player_hit_x[16], player_hit_y[16];
short player_hit_timer[16];
unsigned char player_mode[16];
char float_sprite_overflow[80], terminal_table_error[80], save_error[80], discard_error[80];
long *restore_addresses[512], restore_values[512];

unsigned char terminal_special_case, inventory_override_request, modified_levels[26];
signed char destination_level, loaded_level;
short destination_entry, level_sector_count[26], special_sector;
long terminal_special_counter, destination_x, destination_y;
unsigned long game_clock, last_sequence_clock, last_step_clock;
short left_icon, middle_icon, saved_left_icon, saved_middle_icon, saved_right_icon;
short saved_effect_count, saved_status_flag, saved_item_enabled[8], saved_item_stock[8];
short saved_item_alternate_stock[8], level_icons[26][3];
struct { short sector_id, active; } level_sector_ids[26][32];
struct { long x, y; } level_sector_x[26][32];
char mod_extension[8];

unsigned char previous_mode[ACTOR_SLOTS], actor_engaged[ACTOR_SLOTS], actor_has_fired[ACTOR_SLOTS];
unsigned char actor_recovery_counter[ACTOR_SLOTS], actor_profile[ACTOR_SLOTS];
unsigned char actor_sequence_initial[ACTOR_SLOTS];
short defer_mode_change;
long actor_x[ACTOR_SLOTS], actor_y[ACTOR_SLOTS];

unsigned short sqrtable[4096];
unsigned long random_seed;
short difficulty_divisor;
char invalid_difficulty_message[80];

static volatile int last_call;
void update_board_3_script(void) { last_call = 3; }
void update_board_4_script(void) { last_call = 4; }
void start_sequence(int slot) { last_call = 5; }
void sequence_remove_sprite(int slot) { last_call = 6; }
void play_sound(int sound, long x, long y, int repeat) { last_call = 7; }
void activate_sector(int sector) { last_call = 9; }
void move_actor(int actor, long y, long x, int sector, long turn_x, long turn_y) { last_call = 10; }

void main_run(void) { last_call = 12; }
int insertsprite(int sector, int stat) { last_call = 13; return -1; }
int load_build_map(const char *path, long *x, long *y, long *z, short *angle, short *sector)
{
    last_call = 14;
    return -1;
}
int find_sprite_type(short tile) { last_call = 15; return -1; }
short spawn_sprite_at_position(short tile, const void *position, short sector)
{
    last_call = 16;
    return -1;
}
void move_sprite(int sprite_id, long x, long y, int z, int ceil, int floor, int clip)
{
    last_call = 17;
}
void initialize_board_entry(int entering) { last_call = 18; }
void play_positioned_sound(const char *name, int repeat, int id, long *x, long *y, int mode)
{
    last_call = 19;
}
void draw_status_message(long x, long y, const unsigned char *text, long color, long flags)
{
    last_call = 20;
}

int changespritesect(short slot, short sector_id) { last_call = 21; return 0; }
void dispatch_hit_event(int tag) { last_call = 22; }
int deletesprite(short slot) { last_call = 23; return 0; }
void apply_terminal_special_case(void) { last_call = 24; }
int save_build_map(const char *path, const long *x, const long *y, const long *z,
                   const short *angle, const short *sector_id)
{
    last_call = 25;
    return 0;
}
int select_item(int item) { last_call = 26; return 0; }
void refresh_inventory(void) { last_call = 27; }
void update_sector_events(void) { last_call = 28; }
void update_periodic_sequences(void) { last_call = 29; }
void update_proximity_sprites(void) { last_call = 30; }
void update_moving_sprite_physics(void) { last_call = 31; }
void update_sector_panning(void) { last_call = 32; }
void update_fall_triggers(void) { last_call = 33; }
void update_level_effects(int level) { last_call = 34; }
void initialize_destination(int level, long x, long y, int entry, unsigned flags) { last_call = 35; }
void update_actor_states(void) { last_call = 36; }
void schedule_crush_view_kick(short amount) { last_call = 37; }
void update_actor_common(int actor) { last_call = 38; }
void profile_one_mode_one(short actor, short flags) { last_call = 39; }
void profile_one_mode_two(short actor, short flags, long x, long y, long z, short sect, short tile)
{
    last_call = 40;
}
void profile_one_mode_three(int actor, int flags) { last_call = 41; }
void profile_one_mode_four(int actor, int flags) { last_call = 42; }
void profile_one_mode_five(int actor, int flags) { last_call = 43; }
void profile_one_mode_six(int actor, int flags) { last_call = 44; }
void profile_two_mode_one(short actor, short flags) { last_call = 45; }
void profile_two_mode_two(short actor, short flags, long x, long y, long z, short sect, short tile)
{
    last_call = 46;
}
void profile_two_mode_three(int actor, int flags) { last_call = 47; }
void profile_two_mode_four(int actor, int flags) { last_call = 48; }
void profile_two_mode_five(int actor, int flags) { last_call = 49; }

int main(void) { return 0; }
