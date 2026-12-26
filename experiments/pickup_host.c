/* Link-only state and callbacks for modules beyond the pickup control. */
long player_x[16], player_y[16], player_z[16], player_horizon[16];
unsigned char left_icon, middle_icon, right_icon;
short effect_count, status_flag, status_left_tenths, difficulty_divisor;
#ifdef BOARD_CONTROL
long status_right_tenths[16];
#else
long status_right_tenths;
#endif
long selected_inventory_slot;
short interaction_state_729dc[16], inventory_grid[6][6];
short item_enabled[8], item_stock[8], item_alternate_stock[8];
short listed_sprite_count, listed_sprites[4096];
unsigned char sprite_templates[129][31];
#ifndef SEQUENCE_CONTROL
char record_icon_error[32], record_type_error[32];
#endif
const char invalid_difficulty_message[] = "difficulty";
unsigned char crush_view_kick;
long crush_view_before, crush_view_after;
void play_sound(int sound, long x, long y, int count) {}

int text_archive_open, text_archive_handle, text_archive_index, text_archive_records;
unsigned char text_archive_record[46], *active_text_message;
long text_message_timeout;
const char error_newline[] = "\n";

#include "subsys.h"
unsigned char shutdown_network, shutdown_audio, shutdown_cd, shutdown_timer;
unsigned char shutdown_keyboard, shutdown_video, shutdown_group, shutdown_text;
const char shutdown_message[] = "Fate Game Over.\n";
void shutdown_cd_audio(void) {}
void shutdown_step_b(void) {}
void shutdown_step_d(void) {}
void shutdown_step_e(void) {}

signed char loaded_level;
unsigned char quit_requested;
short special_sector, weapon_action, alternate_fire_requested, player_action, action_latch;
long loop_last_tick, ticks_per_step;
#ifndef BOARD_CONTROL
char board_filename[128], level_names[26][20];
signed char current_board;
short trigger_count, holding_sprite, player_sector[16];
long input_clock;
unsigned long input_read_index, input_frame;
#endif
#ifndef VIEW_CONTROL
short viewed_player;
void process_gameplay_frame(void) {}
#endif
void update_mouse_held_sprite(void) {}
void spawn_counted_player_effect(void) {}
void update_gameplay(void) {}
void render_playback_frame(short player, long elapsed) {}
void loop_finish(void) {}
