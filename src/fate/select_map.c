/* The table holds 26 basenames followed by a TERM sentinel. */
extern char board_filename[], level_names[][20];

#pragma data_seg("CONST", "DATA")
const char selection_terminator[] = "TERM";
const char selection_extension[] = ".map";
#pragma data_seg()

extern signed char current_board, loaded_level;
extern char *strcpy(char *, const char *), *strcat(char *, const char *);
extern int stricmp(const char *, const char *);

int main_load_selection(char *name)
{
    strcpy(board_filename, name);
    for (current_board = 0; (long)current_board <= 25; current_board++) {
        if (!stricmp(board_filename, level_names[current_board])) goto found;
        if (!stricmp(level_names[current_board], selection_terminator))
            return -1;
    }
    return -1;
found:
    loaded_level = current_board;
    strcat(board_filename, selection_extension);
    return 0;
}
