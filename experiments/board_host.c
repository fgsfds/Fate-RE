/* Link-only state and callbacks for the two map loaders. The historical
 * engine supplies loadboard, updatesector and the world arrays. */
struct door { short id, active; } level_sector_ids[26][32];
struct center { long x, y; } level_sector_x[26][32];
short level_sector_count[26], pan_sectors[64];
signed char current_board;
char error_buffer[256], board_filename[128], level_names[26][20];
#ifdef SEQUENCE_CONTROL
const char board_not_found_message[] = "missing";
#else
const char pan_overflow[] = "pan", board_not_found_message[] = "missing";
#endif
const char board_door_limit_message[] = "initial", door_limit_message[] = "doors";
const char destination_map_extension[] = ".map", modified_map_extension[] = ".mod";
const char numbered_board_extension[] = "%d.map", custom_start_missing_board[] = "custom";
const char default_start_missing_board[] = "normal";
short trigger_count, map_mode, button_latch_disabled, held_sprite;
short map_x, map_scale_or_y, player_sector[16], player_angle[16];
short actor_sprite_index[501], sprite_actor_index[4096];
short board_state_7494c[16], board_state_1cf6c[4096];
long frame_old_x[16], frame_old_y[16], frame_old_z[16], frame_old_horizon[16], frame_old_height[16];
short frame_old_angle[16];
short activation_sprite_count, board_state_7deca, activation_sprite_index[4097];
unsigned char activation_counter[4097];
#ifdef VIEW_CONTROL
unsigned char message_length;
#else
unsigned char message_length, board_state_3d02, input_mode;
#ifdef TELEPORT_CONTROL
long numinterpolations, startofdynamicinterpolations;
#else
long animatecnt, numinterpolations, startofdynamicinterpolations;
#endif
#endif
long *curipos[1024], oldipos[1024], bakipos[1024];
#ifdef VIEW_CONTROL
long input_read_index, input_frame;
#else
long input_read_index, input_frame, received_write_index;
#endif
Input frame_current_input[16];
short fountain_wall[16], fountain_count[16], slime_sound_count[17];
short teleport_count, wall_pan_count, floor_pan_count, drag_count;
short swing_count, rotating_sector_count, subway_count, pan_sector_count, pan_wall_count;
#ifndef BOARD_ENTRY_CONTROL
short floor_pan_sectors[64];
#endif
short teleport_sectors[64], wall_pan_sectors[64], pan_walls[128];
short drag_dx[16], drag_dy[16];
#ifndef BOARD_ENTRY_CONTROL
short drag_sectors[16];
#endif
long drag_min_x[16], drag_min_y[16], drag_max_x[16], drag_max_y[16], drag_z[16];
short rotating_sectors[4], rotating_angle[4];
long rotating_x[4], rotating_y[4], rotating_wall_x[4][16], rotating_wall_y[4][16];
long selection, board_state_630bc[16], board_state_62edc[16], frame_player_height[16];
unsigned char player_mode[16];
short frame_previous_sector[16], player_sprite[16], status_minimum_width;
short board_state_6304c[16], board_state_6317c[16];
#ifdef VIEW_CONTROL
long frame_sprite_positions[4096][3], actor_clock;
#else
/* Retain the original host's BSS order. Watcom orders these scratch
 * definitions by C identifier before applying the external spelling. */
#pragma aux rotate_saved_clock "_input_clock";
long frame_sprite_positions[4096][3], actor_clock, rotate_saved_clock;
#endif

void restore_board_actor_sprites(void) {}
void initialize_board_sprite_state(void) {}
#ifndef BOARD_ENTRY_CONTROL
void finalize_board_state(long sector) {}
#endif
void init_crush_bank(int bank) {}
void activate_initial_crushers(int bank) {}
#ifdef BOARD_ENTRY_CONTROL
unsigned char board_player_palette[256];
#else
void initialize_board_entry(short player) {}
#endif
short spawn_sprite_at_position(short type, const void *position, short sector) { return -1; }
void set_sprite_motion(int id, long x, long y, int z, int a, int b, int c) {}
