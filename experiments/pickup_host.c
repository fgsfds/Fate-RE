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
unsigned char record_lookup_entries[129][31];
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
const char text_archive_filename[] = "archive";
const char text_seek_error[] = "seek", text_read_error[] = "read";
const char error_newline[] = "\n";

char shutdown_network, shutdown_b, shutdown_c, shutdown_d;
char shutdown_e, shutdown_video, shutdown_group, shutdown_h;
char shutdown_message[32], main_resource[80], selection_names[26][20];
char selection_terminator[20], selection_extension[5];
signed char selection_scan, selection_current;
void shutdown_step_b(void) {}
void shutdown_step_c(void) {}
void shutdown_step_d(void) {}
void shutdown_step_e(void) {}
void shutdown_step_h(void) {}

char loop_exit;
short loop_candidate, loop_request_a, loop_request_b, loop_candidate_b;
#ifdef VIEW_CONTROL
short loop_toggle_a, loop_toggle_b, loop_skip_neighbors;
long loop_last_tick, loop_updates;
#else
short loop_toggle_a, loop_toggle_b, loop_skip_neighbors, loop_sector, loop_scale;
long loop_last_tick, loop_queue_read, loop_queue_write, loop_updates, main_state_b;
#endif
void loop_poll(void) {}
#ifndef VIEW_CONTROL
void loop_process(void) {}
#endif
void loop_special(void) {}
void loop_render(void) {}
void loop_timing(long scale, long elapsed) {}
void loop_finish(void) {}
