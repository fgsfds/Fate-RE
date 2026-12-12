/* Six packed terminals per level. The scan expects a sentinel within five. */
#pragma pack(1)
typedef struct {
    long x, y, destination_x, destination_y;
    unsigned char level, reserved[3];
    short entry, extra;
} Terminal;
#pragma pack()

typedef char CheckTerminal[sizeof(Terminal) == 24 ? 1 : -1];

extern Terminal teleport_terminals[][6];
extern signed char current_level;
extern unsigned char destination_level, terminal_special_case;
extern short destination_entry;
extern short terminal_projectiles[], projectile_count, moving_sprite_count, float_sprite_count;
extern short active_sequence_count;
extern long player_x, player_y, destination_x, destination_y;
extern long status_right_tenths, terminal_special_counter;
extern char terminal_table_error[];

extern long absolute_long(long);
extern void remove_engine_sprite(int), apply_terminal_special_case(void);
extern void report_game_error(const char *);

void check_teleport_terminals(void)
{
    short terminal, projectile;
    long x, y;
    int level, slot;
    int moving;

    for (terminal = 0; (long)terminal < 5L; ++terminal) {
        x = teleport_terminals[current_level][terminal].x;
        if (x == -1)
            return;
        y = teleport_terminals[current_level][terminal].y;
        if (absolute_long((long)((unsigned long)x - player_x)) >= 256 ||
            absolute_long((long)((unsigned long)y - player_y)) >= 256)
            continue;

        /* Remove projectiles even if another active sprite blocks the teleport. */
        for (projectile = 1; projectile <= projectile_count; ++projectile)
            remove_engine_sprite(terminal_projectiles[projectile]);
        projectile_count = 0;
        moving = moving_sprite_count;
        if (float_sprite_count + moving + active_sequence_count)
            continue;

        level = current_level;
        slot = terminal;
        destination_x = teleport_terminals[level][slot].destination_x;
        destination_y = teleport_terminals[level][slot].destination_y;
        destination_level = teleport_terminals[level][slot].level;
        destination_entry = teleport_terminals[level][slot].entry;
        if (level == 5 && slot == 1) {
            terminal_special_case = 1;
            status_right_tenths = 100;
            terminal_special_counter = 0;
            apply_terminal_special_case();
        }
    }
    report_game_error(terminal_table_error);
}
