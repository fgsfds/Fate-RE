/* Link-only state for the DOS multiplayer trial. Never run this image.
 * Shared structures preserve member access widths. Storage order is local. */
#include "bgeom.h"
#include "bsprite.h"
#include "syncin.h"

#define FATE_SYNCPLAY
#include "inpstate.c"

volatile long totalclock;
unsigned long last_tick, input_read_index, processed_frame_count, actor_clock;
long event_write_index, event_read_index;
volatile unsigned char key_state[256];
unsigned char packet[546], timer_enabled, network_enabled;
Input local_input, previous_local_input, second_player_input;
Input current_input[16], previous_input[16], frame_current_input[16];
Input frame_recorded_input[16384][2];
long recorded_frame_count, frame_recording_mode;
long second_player_selection, second_player_forward, second_player_strafe, second_player_turn;

short player_angle[16], player_sector[16], player_sprite[16];
short frame_old_angle[16], frame_previous_sector[16];
long player_x[16], player_y[16], player_z[16], frame_player_height[16], status_right_tenths[16];
long frame_old_x[16], frame_old_y[16], frame_old_z[16], frame_old_height[16], frame_old_horizon[16];
char player_mode[16];
short viewed_player;
long randomseed;

sectortype sector[1024];
walltype wall[8192];
spritetype sprite[4096];
long sprite_old_positions[4096][3];
short headspritesect[1025], headspritestat[1025], nextspritesect[4096], nextspritestat[4096];
signed char frame_status_mask[1025];
short listed_sprite_count, listed_sprites[1024];
char listed_sprite_error_buffer[256], listed_sprite_overflow_text[80];
long move_ceiling_z, move_ceiling_hit, move_floor_z, move_floor_hit;

short numsectors, board_sector_queue[1024], sintable[2048];
short tilesizx[4096], tilesizy[4096];
unsigned char show2dsector[128], show2dwall[1024], show2dsprite[512], automapping;
char gotsector[128];
long waloff[4096], picanm[4096];
long smoothratio, xdim, ydim, yxaspect, windowx1, windowy1, windowx2, windowy2;

/* Different stores keep temporary providers distinct in the map. */
static volatile int last_call;
void report_game_error(void) { last_call = 1; }
void clipmove(void) { last_call = 2; }
void changespritesect(void) { last_call = 3; }
void getzrange(void) { last_call = 4; }
void updateinterpolations(void) { last_call = 5; }
void update_player_motion(void) { last_call = 6; }
void do_animations(void) { last_call = 7; }
void update_board_environment(void) { last_call = 8; }
void rotate_network_lead_player(void) { last_call = 9; }
void getmousevalues(void) { last_call = 10; }
void scale_mouse(void) { last_call = 11; }
void setbrightness(void) { last_call = 12; }
void drawline256(void) { last_call = 13; }
void rotatesprite(void) { last_call = 14; }
void loadtile(void) { last_call = 15; }
