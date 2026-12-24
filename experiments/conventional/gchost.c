/* Link-only providers for modules outside the startup experiment. Never
 * execute this image. These capacities are local to the trial. Several
 * field views still have separate storage, pending shared structure types.
 * The game supplies main, Build supplies ksqrt and Watcom supplies the CRT. */
char main_group_name[80], main_load_error[80], main_default_selection[80];
char main_resource[80], main_cleanup_message[80];
short connecthead, connectpoint2[16], main_indices[502];
struct { short saved, current; } main_records[502];
long main_before_players, main_state_a, main_state_b, main_state_c, main_finished;

char save_copy_prefix[6], restore_copy_prefix[6];
char save_extension[8], restore_extension[8], restore_space[2];
char save_mod_extension_and_space[8], restore_mod_extension[8];
char save_copy_options[16], restore_copy_options[16];
char save_copy_error[80], restore_copy_error[80], error_buffer[256];
char level_names[32][20];
unsigned char modified_levels[32];
signed char current_level;

short activation_sprite_index[16], activation_sprite_count, advance_clock;
unsigned char activation_counter[16];
long player_x[16], player_y[16], player_z[16];
short player_sector[16], player_sprite[16], player_angle[16];
long proximity_sprite_y[4096], proximity_sprite_z[4096];
short proximity_sprite_tile[4096], proximity_sprite_sector[4096];
short sequence_actor_sprite[501], sequence_actor_sector[501], sequence_tile_height[4096];
long sequence_actor_x[501], sequence_actor_y[501], sequence_actor_z_offset[501];
unsigned char actor_kind[501], sequence_actor_state[501], sequence_actor_flag[501];
unsigned char sequence_actor_first[501], sequence_actor_frame[501];
unsigned char sequence_sprite_yrepeat[4096];
long sector_floor_z[1024];

char number_format[8], invalid_difficulty_message[80];
short show_left_icon, show_middle_icon, show_right_icon;
short status_left_value, status_left_tenths, status_right_index, difficulty_divisor;
short status_right_values[16];
long status_right_tenths, panel_top, window_bottom, window_top, window_right, window_left;
unsigned short effect_speed, sqrtable[4096];
short effect_sprite_xvel, effect_sprite_yvel, effect_sprite_zvel, sintable[2048];
short melee_enabled, melee_horizon, melee_mode, melee_sound_flag;
short headspritestat[1025], nextspritestat[4096], sprite_actor_index[4096];
float force_normalizer, force_numerator, force_cap, force_vertical;

struct { short index; unsigned short encoded; } sprite_events[101];
short sprite_event_count, listed_sprite_count, listed_sprites[4096];
char sprite_event_overflow_text[80], record_icon_error[80], record_type_error[80];
unsigned char record_lookup_entries[129][31], sprite_templates[129][31];
unsigned char sprite[4096][44], sprite_visibility[4096];
struct { long x, y, z; } sprite_old_positions[4096];

/* Resolve outstanding names only. These bodies have no gameplay ABI. */
void activate_sprite_at_player(void) {}
void add_listed_sprite(void) {}
void broadcast_network_ready(void) {}
void cansee(void) {}
void deletesprite(void) {}
void draw_number_text(void) {}
void draw_tile(void) {}
void init_object_sequences(void) {}
void initgroupfile(void) {}
void initialize_board_actors(void) {}
void initialize_board_entry(void) {}
void initialize_game_menus(void) {}
void initialize_game_subsystems(void) {}
void insertsprite(void) {}
void main_install_resource(void) {}
void main_load_selection(void) {}
void main_reset_timer(void) {}
void main_run(void) {}
void main_step_d(void) {}
void melee_hitscan(void) {}
void move_actor(void) {}
void parse_startup_arguments(void) {}
void play_sound(void) {}
void read_game_data(void) {}
void register_exit_callback(void) {}
void report_game_error(void) {}
void schedule_crush_view_kick(void) {}
void set_sprite_motion(void) {}
void setsprite(void) {}
void show_intro(void) {}
void start_sequence(void) {}
void updatesector(void) {}
void write_game_data(void) {}
