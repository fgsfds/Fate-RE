/* Link-only stand-ins. Each missing callback has its own address so the
 * switch targets can be distinguished. No game state is loaded or run. */
#include "boardids.h"
#include "bsprite.h"
#include "bgeom.h"

signed char current_level, actor_enabled[ACTOR_SLOTS];
unsigned char actor_board[ACTOR_SLOTS], actor_kind[ACTOR_SLOTS], actor_mode[ACTOR_SLOTS];
short actor_sprite_index[ACTOR_SLOTS], actor_sector[ACTOR_SLOTS], saved_actor_lotag[ACTOR_SLOTS];
short sprite_actor_index[4096], inactive_actor_tiles[ACTOR_SLOTS];
short restored_actor_tile_health_words[ACTOR_SLOTS * 10];
long actor_z_offset[ACTOR_SLOTS], sprite_old_positions[4096 * 3];
SavedActorPosition startup_saved_actor_positions[ACTOR_SLOTS];

short board_script_sprites[16], board5_actor_steps[ACTOR_SLOTS], board5_actors[4];
struct { long x, y; } board5_targets[4];
short board7_reset, board7_present, board7_previous_present, board7_trigger_sectors[8];
long board7_key_consumed;
unsigned char board7_level_flags;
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
short map_mode, button_latch_disabled, held_sprite, map_x, map_scale_or_y;
short turnspritelist[4096], activation_sprite_count, turnspritecnt, activation_sprite_index[4096];
unsigned char activation_counter[16];
char board_filename[128], error_buffer[256], restore_actor_sector_error[128], error_newline[2];
char numbered_extension[8], custom_start_missing_numbered_board[64];
char default_start_missing_numbered_board[64], level_names[32][20];

long status_right_tenths[16], presentation_height, presentation_width;
short viewed_player, status_minimum_width;
char depleted_status_message[64], active_status_format[32];
char status_message_buffer[256], status_depletion_sound[16];


static volatile int last_call;
void update_board_3_script(void) { last_call = 3; }
void update_board_4_script(void) { last_call = 4; }
void start_sequence(int slot) { last_call = 5; }
void sequence_remove_sprite(int slot) { last_call = 6; }
void play_sound(int sound, long x, long y, int repeat) { last_call = 7; }
void activate_sector(int sector) { last_call = 9; }
void move_actor(int actor, long y, long x, int sector, long turn_x, long turn_y) { last_call = 10; }
void update_actor(int actor, int flags, long x, long y, long z, int sector) { last_call = 11; }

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

int main(void) { return 0; }
