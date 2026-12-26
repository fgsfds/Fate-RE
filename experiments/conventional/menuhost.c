/* Link-only menu harness. Do not execute this image. Storage capacity is
 * local to the trial. WLINK resolves the DOS and C calls from CLIB3R. */
#include "saverow.h"
#include "bgeom.h"
#include "bsprite.h"

MenuRecord *active_menu_entries[32], *main_entries[8], *pause_entries[8];
MenuRecord *options_entries[6], *confirm_entries[2];
MenuRecord *demo_entries[3], *save_slot_menu_rows[10], save_menu_records[10];
unsigned confirm_selection, settings_selection, options_selection;
unsigned main_menu_selection, menu_selection, *menu_selection_storage;
unsigned long enabled_menu_entries, gore_mode;
long menu_mouse_x, menu_mouse_y, menu_entry_count;
long menu_dispatch_active, menu_saved_tick, game_in_progress, loaded_game_ready;
short difficulty_divisor, new_game_requested, mouse_dx, mouse_dy;
long presentation_width, presentation_height, totalclock;

long editing_save_slot;
unsigned char save_preview_lock;
unsigned char *save_preview_pixels, save_name_key_ascii[256];
short preview_angle[16], preview_previous_angle[16], preview_sector[16], preview_sprite[16];
unsigned long preview_x[16], preview_y[16], preview_z[16], preview_horizon[16], preview_phase[16];
unsigned long preview_previous_x[16], preview_previous_y[16], preview_previous_z[16];
unsigned long preview_previous_horizon[16], preview_previous_phase[16];
long preview_scale, waloff[4096];
short listener_index, weapon_tile, weapon_x_offset, weapon_y_offset, tilesizy[4096];
spritetype sprite[32];
sectortype sector[32];
unsigned char weapon_input[5 * 16];

MenuRecord *help_back_entries[1];
unsigned back_selection, help_page_selection, help_selection, difficulty_selection;
unsigned audio_menu_selection, control_limits_selection;
unsigned mouse_sensitivity_selection, mouse_menu_selection;
unsigned short mouse_input_actions;
short mouse_buttons;
unsigned char mouse_key_state[256];
unsigned long audio_flag_a, audio_flag_b;
long audio_level_a, audio_level_b;
MenuRecord *difficulty_entries[8], *help_entries[8], *controller_entries[8];
MenuRecord *mouse_entries[8], *mouse_button_entries[8], *audio_entries[8];
MenuRecord *limits_entries[8], *help_extra_entries[8];
MenuRecord *key_entries[25], *key_confirm_entries[2], *key_action_entries[3];
unsigned key_confirm_selection, key_menu_selection, key_settings_selection;
char key_menu_rows[25][30];
unsigned char *active_text_message;
long text_message_timeout;
volatile unsigned char character_types[256];
long status_right_tenths, intro_visibility;
long window_bottom, window_top, window_right, window_left;
short tilesizx[4096];
walltype wall[1024];
short action_latch, alternate_fire_requested, holding_sprite, player_action;
short pskybits_fate, pskyoff[256], special_sector, trigger_count, weapon_action;
unsigned long input_frame, input_read_index;
long input_clock, ticks_per_step;
char board_filename[80], current_board, loaded_level;
unsigned char network_enabled, network_settings, timer_enabled, quit_requested;

/* External subsystems are outside this trial. */
void allocache(void) {}
void classify_sector_hit(void) {}
void dispatch_ticks(void) {}
void draw_screen_text(void) {}
void clearview(void) {}
void dispatch_period(void) {}
void draw_weapon_overlay(void) {}
void drawmasks(void) {}
void drawrooms(void) {}
void loadtile(void) {}
void nextpage(void) {}
void play_sound(void) {}
void presentation_input(void) {}
void presentation_reset(void) {}
void report_game_error(void) {}
void rotatesprite(void) {}
void setviewback(void) {}
void setviewtotile(void) {}
void allocate_permanent_tile(void) {}
void initialize_game_audio(void) {}
void initialize_game_timer(void) {}
void initialize_network(void) {}
void initialize_ripple_tables(void) {}
void initialize_sound_slots(void) {}
void initialize_video_console(void) {}
void install_keyboard_interrupt(void) {}
void interact_with_sector_sprites(void) {}
void load_art_files(void) {}
void load_sound_archive(void) {}
void load_video_settings(void) {}
void loop_finish(void) {}
void print_video_settings_help(void) {}
void process_gameplay_frame(void) {}
void render_playback_frame(void) {}
void reset_mouse_driver(void) {}
void restore_keyboard_interrupt(void) {}
void restore_text_video_mode(void) {}
void save_video_settings(void) {}
void shutdown_cd_audio(void) {}
void shutdown_game_audio(void) {}
void shutdown_game_timer(void) {}
void spawn_counted_player_effect(void) {}
void uninitengine(void) {}
void uninitgroupfile(void) {}
void uninitmultiplayers(void) {}
void update_gameplay(void) {}
void update_mouse_held_sprite(void) {}
int main(void) { return 0; }
