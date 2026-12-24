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

/* The original return paths branch into other functions. Keep each
 * distinct pending a link that exports the actual internal labels. */
void menu_restore_without_ebp(void) {}
void menu_return(void) {}
void menu_selection_return(void) {}
void restore_saved_registers(void) {}
void small_text_return(void) {}

/* External subsystems are outside this trial. */
void allocache(void) {}
void clearview(void) {}
void dispatch_period(void) {}
void draw_menu_entries(void) {}
void draw_menu_text(void) {}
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
void reset_menu_animation_clock(void) {}
void rotatesprite(void) {}
void run_audio_menu(void) {}
void run_control_limits_menu(void) {}
void run_difficulty_menu(void) {}
void run_help_menu(void) {}
void run_keyboard_settings(void) {}
void run_mouse_settings(void) {}
void save_game_configuration(void) {}
void setviewback(void) {}
void setviewtotile(void) {}
void trim_and_uppercase(void) {}
int main(void) { return 0; }
