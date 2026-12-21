/* Load a board, initialize connected players and run the startup sequence. */
typedef struct { short saved, current; } MainRecord;
extern char main_group_name[], main_load_error[], main_default_selection[];
extern short connecthead, connectpoint2[], main_indices[];
extern MainRecord main_records[];
extern long main_before_players, main_state_a, main_state_b, main_state_c, main_finished;
extern void main_prepare_callback(void);
extern int register_exit_callback(void (*)(void));
extern void init_object_sequences(void);
extern long initgroupfile(char *);
extern void parse_startup_arguments(char *);
extern long main_load_selection(char *);
extern void report_game_error(const char *);
extern void initialize_game_subsystems(void), initialize_board_actors(void);
extern char main_resource[];
extern void main_install_resource(char *);
extern void initialize_game_menus(void), initialize_board_entry(short);
extern void main_reset_timer(void);
extern void main_step_d(void), broadcast_network_ready(void), show_intro(void), main_run(void);

void main(int argc, char **argv)
{
    char selection[80];
    long player;

    register_exit_callback(main_prepare_callback);
    init_object_sequences();
    initgroupfile(main_group_name);
    selection[0] = 0;
    parse_startup_arguments(selection);
    if (selection[0]) {
        if (main_load_selection(selection))
            report_game_error(main_load_error);
    } else {
        main_load_selection(main_default_selection);
    }

    initialize_game_subsystems();
    initialize_board_actors();
    main_install_resource(main_resource);
    initialize_game_menus();
    main_before_players = 0;
    for (player = connecthead; player >= 0; player = connectpoint2[player])
        initialize_board_entry((short)player);
    main_reset_timer();
    main_state_a = 0;
    main_state_b = 0;
    main_state_c = 0;
    for (player = 0; player <= 500;) {
        player++;
        main_indices[player] = -1;
        main_records[player].current = main_records[player].saved;
    }
    main_step_d();
    broadcast_network_ready();
    show_intro();
    main_run();
    main_finished = 1;
}
