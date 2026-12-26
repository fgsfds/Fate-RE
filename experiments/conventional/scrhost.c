/* Link-only stand-ins. Each missing callback has its own address so the
 * switch targets can be distinguished. No game state is loaded or run. */
#include "bsprite.h"

signed char dispatch_actor_enabled[512], current_level;
unsigned char dispatch_actor_board[512];
short player_sector;
long player_x, player_y, player_z;
spritetype sprite[4096];

short board5_actor_steps[512], board5_actors[4], board5_script_sprites[512], advance_clock;
short sequence_actor_sector[512], sequence_actor_sprite[512], saved_actor_lotag[512];
unsigned char actor_kind[512], sequence_actor_flag[512];
long board5_target_x[8], board5_target_y[8];

short board7_reset, board7_present, board7_previous_present, board7_trigger_sectors[8];
short board7_sector_head, nextspritesect[4096], board7_sector_lotag[1024 * 20];
short board7_key_wall_tile, sprite_event_count;
long board7_key_consumed;
unsigned char board7_level_flags;
struct { short sprite, target; } sprite_events[512];

static volatile int last_call;
void update_board_3_script(void) { last_call = 3; }
void update_board_4_script(void) { last_call = 4; }
void start_sequence(int slot) { last_call = 5; }
void sequence_remove_sprite(int slot) { last_call = 6; }
void play_sound(int sound, long x, long y, int repeat) { last_call = 7; }
void updatesector(long x, long y, short *sector) { last_call = 8; }
void activate_sector(int sector) { last_call = 9; }
void move_actor(int actor, long y, long x, int sector, long turn_x, long turn_y) { last_call = 10; }
void update_actor(int actor, int flags, long x, long y, long z, int sector) { last_call = 11; }

int main(void) { return 0; }
