/* Clocks, HUD state and the map list read by the game and its menus. */
long loop_last_tick = 0;
long last_sequence_clock = 0;
long last_frame_tick = 0;
short show_left_icon = 0;
short show_middle_icon = 0;
short show_right_icon = 0;
short horizontal_run_toggle = 0;
signed char destination_level = -1;

/* Each map name slot is 20 bytes wide, including the terminating NUL. */
char level_names[27][20] = {
    "nukeland", "v15", "security", "alter", "power", "power2", "basment", "start",
    "tst08", "tst09", "tst10", "tst11", "tst12", "tst13", "tst14", "tst15",
    "tst16", "tst17", "tst18", "tst19", "tst20", "tst21", "tst22", "tst23",
    "tst24", "doors", "TERM"
};
