/* Link-only providers for the board update trial. Do not execute this image.
 * Array capacities isolate symbols here and do not prescribe the demo layout. */
#define FATE_BOARD_UPDATES
#include "inithost.c"
#include "syncin.h"
#include "kbdvect.h"

/* Shared player and sprite state. Sector, wall and sprite storage and
 * the first-player views come from the crusher host. */
long player_z[16], lockclock, randomseed;
short connecthead, connectpoint2[16], ocursectnum[16], ang[16];
short myconnectindex;
Input frame_current_input[16], current_input[16], previous_input[16];
Input local_input, previous_local_input;
unsigned long message_deadline;
unsigned char message_length;
char message_text[255], rotate_local_lead_message[18], rotate_remote_lead_format[64];
KeyboardHandler previous_keyboard_vector;
volatile unsigned char key_state[256], key_fifo[64], key_fifo_read, key_fifo_write;
volatile unsigned char scan_code, previous_scan_code, extended_scan_offset, keyboard_port_scratch;
short hit_sprite_list_head[1025], next_sprite_stat[4096], sintable[2048], radarang[1280];
signed char current_board;
char door_close_sound[64];
CrusherSprite tsprite[4096];
long sprite_old_positions[4096][3];
long smoothratio, spritesortcnt;
unsigned long picanm[4096], processed_frame_count;
/* Playback shares the keyboard, input history, timer and viewer with the
 * game loop. cfgdata supplies the initialized state for all consumers. */
unsigned long input_frame, random_seed;
Input input_history[256][16], frame_recorded_input[2 * 16384];
long playback_frame_count, totalclocklock;
short status_minimum_width;
long presentation_width, presentation_height;
char teleport_sound_name[32];
unsigned char show_2d_sectors[128];

int radial_sample_count[32], ripple_speed[32], ripple_radius[32];
unsigned int radial_x_offsets[32 * 128], radial_y_offsets[32 * 128];
int ripple_count, ripple_frame, ripple_origin_x[32], ripple_origin_y[32];
unsigned char ripple_wave[128], ripple_buffer[130][132];

short left_icon, middle_icon, right_icon;
short interaction_state_729dc[16];
long selected_inventory_slot;
volatile unsigned long game_clock;
unsigned long last_frame_tick;
volatile short frame_direction, animation_limit, requested_weapon;
volatile short projectile_frame, projectile_type;
short weapon_x_offset, weapon_y_offset;

short warpsectorcnt, warpsectorlist[1024], turnspritecnt, turnspritelist[4096];
short xpanningsectorcnt, xpanningsectorlist[1024], ypanningwallcnt, ypanningwalllist[8192];
short floorpanningcnt, floorpanninglist[1024];
short dragsectorcnt, dragsectorlist[64], dragxdir[64], dragydir[64];
long dragx1[64], dragx2[64], dragy1[64], dragy2[64], dragfloorz[64];
short swingcnt, swingwall[64][5], swingsector[64];
short swingangopen[64], swingangclosed[64], swingangopendir[64], swingang[64], swinganginc[64];
long swingx[64][8], swingy[64][8];
short revolvecnt, revolvesector[64], revolveang[64];
long revolvex[64][16], revolvey[64][16], revolvepivotx[64], revolvepivoty[64];
short subwaytrackcnt, subwaytracksector[16][128], subwaynumsectors[16];
long subwaystop[16][8], subwaystopcnt[16], subwayx[16], subwaygoalstop[16];
long subwayvel[16], subwaypausetime[16];
long subwaytrackx1[16], subwaytrackx2[16], subwaytracky1[16], subwaytracky2[16];

/* Preserve distinct external destinations in the linker map. */
static volatile int last_call;
int lookup_record_value(short item) { last_call = 1; return item; }
int select_item(int item) { last_call = 2; return item; }
void remove_listed_sprite(short item) { last_call = 3; }
void fire_player_projectile(short type) { last_call = 4; }
void dragpoint(int point, long x, long y) { last_call = 6; }
void setsprite(int slot, long x, long y, long z) { last_call = 7; }
void wsayfollow(char *name, int f, int v, long *x, long *y, int flags) { last_call = 8; }
void rotatepoint(long x, long y, long px, long py, int angle, long *rx, long *ry) { last_call = 9; }
void activate_sector(int index) { last_call = 11; }
void makepalookup(int table, unsigned char *ramp, int r, int g, int b, int mode) { last_call = 12; }
void prepare_loaded_board(const char *name) { last_call = 13; }
void process_playback_frame(void) { last_call = 14; }
void render_playback_frame(int player, long ratio) { last_call = 15; }
void uninitmultiplayers(void) { last_call = 16; }
void shutdown_step_b(void) { last_call = 17; }
void shutdown_step_d(void) { last_call = 18; }
void shutdown_engine(void) { last_call = 19; }
void uninitgroupfile(void) { last_call = 20; }
void initialize_video_mode(void) { last_call = 21; }
void setview(long x0, long y0, long x1, long y1) { last_call = 22; }
void draw_view_border(long x, long y, short tile, signed char shade, long x0, long y0,
                      long x1, long y1, unsigned char flags) { last_call = 23; }
int pushmove(long *x, long *y, long *z, short *sector, long radius, long top,
             long bottom, long mask) { last_call = 24; return 0; }
