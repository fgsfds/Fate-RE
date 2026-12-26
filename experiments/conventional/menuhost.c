/* Link-only menu harness. Do not execute this image. Storage capacity is
 * local to the trial. WLINK resolves the DOS and C calls from CLIB3R. */
#include "saverow.h"

MenuRecord *active_menu_entries[32], *main_entries[8], *pause_entries[8];
MenuRecord *options_entries[6], *settings_entries[5], *confirm_entries[2];
MenuRecord *demo_entries[3], *save_slot_menu_rows[10], save_menu_records[10];
unsigned confirm_selection, settings_selection, options_selection;
unsigned main_menu_selection, menu_selection, *menu_selection_storage;
unsigned long enabled_menu_entries, gore_mode, menu_animation_clock;
long menu_mouse_x, menu_mouse_y, menu_marker_scale[32];
long menu_tile_frame, menu_color_frame, menu_entry_count, menu_loop_state;
long menu_dispatch_active, menu_saved_tick, game_in_progress, loaded_game_ready;
short difficulty_divisor, new_game_requested, mouse_dx, mouse_dy;
long presentation_width, presentation_height, totalclock, loading_caption_columns;
char confirm_menu_title[32], settings_menu_title[32], options_menu_title[32];
char main_menu_title[32], load_menu_title[32], save_menu_title[32];
char gore_on_caption[16], gore_off_caption[16], loading_caption[32];

long editing_save_slot;
unsigned char editing_save_slot_name, save_slot_preview_enabled, save_preview_lock;
unsigned char *save_preview_pixels, save_name_key_ascii[256];
char save_names[10][17], save_names_filename[80], save_names_open_error[80];
char save_preview_filename[80], save_preview_format[80], save_slot_name_format[32];
short preview_angle[16], preview_previous_angle[16], preview_sector[16], preview_sprite[16];
unsigned long preview_x[16], preview_y[16], preview_z[16], preview_horizon[16], preview_phase[16];
unsigned long preview_previous_x[16], preview_previous_y[16], preview_previous_z[16];
unsigned long preview_previous_horizon[16], preview_previous_phase[16];
long preview_scale, waloff[4096];
short listener_index, weapon_tile, weapon_x_offset, weapon_y_offset, tilesizy[4096];
unsigned char sprite[44 * 32], sector[40 * 32], weapon_input[5 * 16];

MenuRecord main_menu_records[8], pause_records[8], options_records[6];
MenuRecord confirm_records[2], controller_records[8];
MenuRecord *difficulty_entries[8], *help_entries[8], *controller_entries[8];
MenuRecord *mouse_entries[8], *mouse_button_entries[8], *audio_entries[8];
MenuRecord *limits_entries[8], *help_extra_entries[8];
MenuRecord *key_entries[25], *key_confirm_entries[2], *key_action_entries[3];
MenuRecord key_confirm_records[2], key_action_records[3];
unsigned key_confirm_selection, key_menu_selection, key_settings_selection;
char key_menu_rows[25][30], key_menu_row_format[8];
char key_confirm_title[18], key_settings_title[32], key_menu_title[16];
char key_menu_prompt[12], key_menu_rejected[11];
unsigned char *active_text_message, menu_redraw_pending;
unsigned char menu_off_caption[8], menu_on_caption[8];
volatile unsigned char character_types[256];
long small_text_character_widths[256];
long menu_first_row_y, menu_font_zoom[3], menu_row_height[3], menu_plain_row_height[3];
long status_right_tenths, intro_visibility;
long window_bottom, window_top, window_right, window_left;
short tilesizx[4096], player_sector, player_angle;
long player_x, player_y, player_z, player_horizon;

/* External subsystems are outside this trial. */
void allocache(void) {}
void classify_sector_hit(void) {}
void dispatch_ticks(void) {}
void draw_screen_text(void) {}
void initialize_audio_menu(void) {}
void initialize_control_limits_menu(void) {}
void initialize_demo_menu(void) {}
void initialize_difficulty_menu(void) {}
void initialize_help_menus(void) {}
void initialize_mouse_menus(void) {}
void load_game_configuration(void) {}
void clearview(void) {}
void dispatch_period(void) {}
void draw_weapon_overlay(void) {}
void drawmasks(void) {}
void drawrooms(void) {}
void loadtile(void) {}
void new_game_disabled(void) {}
void nextpage(void) {}
void play_sound(void) {}
void preload_game_tiles(void) {}
void presentation_input(void) {}
void presentation_reset(void) {}
void report_game_error(void) {}
void rotatesprite(void) {}
void run_audio_menu(void) {}
void run_control_limits_menu(void) {}
void run_difficulty_menu(void) {}
void run_help_menu(void) {}
void run_mouse_settings(void) {}
void save_game_configuration(void) {}
void setviewback(void) {}
void setviewtotile(void) {}
int main(void) { return 0; }
