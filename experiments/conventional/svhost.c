/* Storage for the slot records outside the linked subsystems.
 * These declarations only provide distinct link targets for the trial. */
#include "svfields.h"

long frame_player_height[16], board_state_630bc[16];
short board_state_6317c[16], board_state_6304c[16];
unsigned char player_mode[16];
long keyboard_forward, keyboard_strafe, keyboard_turn;
long second_player_selection;
Input second_player_input;
short listener_index, saved_mouse_buttons, brightness;
short map_x, map_scale_or_y, map_offset_y, mouse_buttons, mouse_dx, mouse_dy;
short held_sprite, mouse_motion_disabled;
short smoothed_mouse_dx;
short numwalls;
short prevspritesect[4096];
short prevspritestat[4096];
short numpalookups, pskyoff[256], pskybits_fate;
long visibility, parallaxvisibility, parallaxyoffs;
short fountain_wall[16], fountain_count[16], slime_sound_count[16];
long last_sequence_clock, ticks_per_step, last_step_clock;
unsigned long save_state_287e74, loop_last_tick;
char board_filename[80], level_names[27][20];
short level_sector_count[26];
SavedDoor level_sector_ids[26][32];
SavedCenter level_sector_x[26][32];
SavedIcons level_left_icon[26];
short activation_sprite_count, activation_sprite_index[16];
unsigned char activation_counter[16], modified_levels[26];
unsigned short toggled_word;
long destination_x, destination_y;
short destination_entry, board_state_7494c[16];
short special_sector, trigger_count;
SavedTrigger trigger_sprite[101];
short actor_sprite_index[ACTOR_SLOTS];
unsigned char actor_recovery_counter[ACTOR_SLOTS], actor_visibility_timer[ACTOR_SLOTS];
unsigned char sequence_actor_state[ACTOR_SLOTS], sequence_actor_frame[ACTOR_SLOTS];
unsigned char actor_engaged[ACTOR_SLOTS], actor_has_fired[ACTOR_SLOTS];
long actor_x[ACTOR_SLOTS], actor_y[ACTOR_SLOTS];
short actor_sector[ACTOR_SLOTS], actor_target;
short close_hit_tile, alternate_fire_requested;
short force_attack_frame[16], defer_mode_change[16], player_hit_timer[16];
long player_hit_x[16], player_hit_y[16];
short moving_sprite_count, listed_sprites[1024], pan_sector_count, pan_sectors[64];
short float_sprite_count, float_sprite_list[512], projectile_count, projectile_list[512];
short active_sequence_count, active_sequence_sprites[512];
volatile long vertical_velocity[16], use_near_distance;
volatile short activation_latch[16], activation_near_sector;
volatile short activation_near_wall, activation_near_sprite;
volatile unsigned char horizontal_active[16];
unsigned char save_state_5addc[32], save_state_5adfc[32];
unsigned char save_state_5abbc[64], save_state_5abfc[64];
unsigned char save_state_770ac[4];
char parallaxtype;
signed char loaded_level;
unsigned char destination_level, cursor_mode;
short player_count;

/* Player palette ramp, sprite visibility and the Build math tables. */
unsigned char board_player_palette[256], board_sprite_visibility[512];
unsigned short sqrtable[4096];
long reciptable[2048], fpuasm;
