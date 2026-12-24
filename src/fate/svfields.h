#ifndef FATE_SVFIELDS_H
#define FATE_SVFIELDS_H

#include "actstate.h"
#include "boardini.h"
#include "bsprite.h"

/* Fixed GAMEDATA records. The extents are the serialized array lengths,
 * even when the active player, sprite or level count is smaller. */
#pragma pack(1)
typedef struct {
    unsigned char forward, strafe, turn;
    short buttons;
} SavedInput;
#pragma pack()
typedef struct { short id, active; } SavedDoor;
typedef struct { long x, y; } SavedCenter;
typedef struct { short left, middle, right; } SavedIcons;
typedef struct { short sprite; unsigned short target; } SavedTrigger;
typedef char saved_input_stride[sizeof(SavedInput) == 5 ? 1 : -1];

/* Player positions, view, movement and controls. */
extern short local_player, first_player, next_player[16];
extern long player_x[16], player_y[16], player_z[16], player_horizon[16];
extern long frame_player_height[16], board_state_630bc[16], status_right_tenths[16];
extern short player_angle[16], player_sector[16], frame_previous_sector[16], player_sprite[16];
extern short board_state_6317c[16], board_state_6304c[16];
extern unsigned char player_mode[16];
extern long keyboard_forward, keyboard_strafe, keyboard_turn;
extern long selection, second_player_selection;
extern unsigned short input_actions, rotate_saved_local_word;
extern SavedInput second_player_input, frame_current_input[16], previous_input[16];
extern short listener_index, saved_mouse_buttons, brightness;
extern short map_x, map_scale_or_y, map_offset_y, mouse_buttons, mouse_dx, mouse_dy;
extern short button_latch_disabled, held_sprite, map_mode, mouse_motion_disabled;
extern short smoothed_mouse_dx, inventory_grid[6][6];

/* Build lists and view parameters. */
extern short numsectors, numwalls;
extern spritetype sprite[4096];
extern short headspritesect[1025], headspritestat[1025];
extern short prevspritesect[4096], nextspritesect[4096];
extern short prevspritestat[4096], nextspritestat[4096];
extern short numpalookups, pskyoff[256], pskybits_fate;
extern long visibility, parallaxvisibility, parallaxyoffs;

/* Moving sectors, walls and animation targets. */
extern short board_state_1cf6c[16], board_state_7deca;
extern short teleport_sectors[16], teleport_count, wall_pan_sectors[16], wall_pan_count;
extern short pan_walls[64], pan_wall_count, floor_pan_sectors[64], floor_pan_count;
extern short drag_sectors[16], drag_dx[16], drag_dy[16], drag_count;
extern long drag_min_x[16], drag_min_y[16], drag_max_x[16], drag_max_y[16], drag_z[16];
extern short swing_count, swingwall[32][5], swingsector[32];
extern short swingangopen[32], swingangclosed[32], swingangopendir[32];
extern short swingang[32], swinganginc[32];
extern long swingx[32][8], swingy[32][8];
extern short rotating_sectors[4], rotating_angle[4], rotating_sector_count;
extern long rotating_wall_x[4][16], rotating_wall_y[4][16], rotating_x[4], rotating_y[4];
extern short subwaytracksector[4][128], subwaynumsectors[4], subway_count;
extern long subwaystop[4][8], subwaystopcnt[4], subwaytrackx1[4], subwaytracky1[4];
extern long subwaytrackx2[4], subwaytracky2[4], subwayx[4], subwaygoalstop[4];
extern long subwayvel[4], subwaypausetime[4];
extern short fountain_wall[16], fountain_count[16], slime_sound_count[16];
extern long *restore_addresses[512], restore_values[512], animatevel[512], animateacc[512];
extern long animatecnt;

/* Timing, level progress and puzzle state. */
extern volatile long totalclock;
extern long actor_clock, randomseed, last_sequence_clock, ticks_per_step, last_step_clock;
extern unsigned long last_tick, save_state_287e74, loop_last_tick, last_frame_tick;
extern char board_filename[80], level_names[27][20];
extern short level_sector_count[26];
extern SavedDoor level_sector_ids[26][32];
extern SavedCenter level_sector_x[26][32];
extern SavedIcons level_left_icon[26];
extern short left_icon, middle_icon, right_icon;
extern short activation_sprite_count, activation_sprite_index[16];
extern unsigned char activation_counter[16], modified_levels[26];
extern unsigned short toggled_word;
extern long destination_x, destination_y;
extern short destination_entry, difficulty_divisor, board_state_7494c[16];
extern short interaction_state_729dc[16], special_sector, trigger_count;
extern SavedTrigger trigger_sprite[101];

/* Actor records shared with the startup arrays in boardini.h. */
extern short sprite_actor_index[4096], actor_sprite_index[ACTOR_SLOTS];
extern unsigned char actor_recovery_counter[ACTOR_SLOTS], actor_visibility_timer[ACTOR_SLOTS];
extern unsigned char sequence_actor_state[ACTOR_SLOTS], sequence_actor_frame[ACTOR_SLOTS];
extern unsigned char actor_engaged[ACTOR_SLOTS], actor_has_fired[ACTOR_SLOTS], actor_kind[ACTOR_SLOTS];
extern long actor_x[ACTOR_SLOTS], actor_y[ACTOR_SLOTS];
extern short actor_sector[ACTOR_SLOTS], actor_target;

/* Weapon state, hits and active lists. */
extern short weapon_action, weapon_animation_state, selected_weapon, displayed_weapon;
extern short weapon_tile, weapon_x_offset, weapon_y_offset, close_hit_tile, alternate_fire_requested;
extern short force_attack_frame[16], defer_mode_change[16], player_hit_timer[16];
extern long player_hit_x[16], player_hit_y[16];
extern short moving_sprite_count, listed_sprites[1024], pan_sector_count, pan_sectors[64];
extern short float_sprite_count, float_sprite_list[512], projectile_count, projectile_list[512];
extern short active_sequence_count, active_sequence_sprites[512];

/* These names and widths also occur in the player motion contexts. */
extern volatile long vertical_velocity[16], use_near_distance;
extern volatile short activation_latch[16], activation_near_sector;
extern volatile short activation_near_wall, activation_near_sprite;
extern volatile unsigned char horizontal_active[16];

/* Only the matching save and load calls address these five blocks.
 * Preserve their storage without assuming an element type. */
extern unsigned char save_state_5addc[32], save_state_5adfc[32];
extern unsigned char save_state_5abbc[64], save_state_5abfc[64];
extern unsigned char save_state_770ac[4];

/* One-byte fields keep the original shared count/size setup. */
extern signed char input_forward, input_strafe, input_turn;
extern unsigned char rotate_saved_local_a, rotate_saved_local_b, rotate_saved_local_c;
extern char parallaxtype;
extern signed char loaded_level, current_board;
extern unsigned char destination_level, cursor_mode;

#endif
