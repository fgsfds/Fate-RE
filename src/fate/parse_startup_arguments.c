/* Parse DOS launch options and take the first map name. */
extern int argument_count;
extern char **argument_vector;
extern const char map_extension[], extension_separator[];
extern const char *command_line_options[];
extern int force_video_setup;

extern void startup_copy_name(char *, const char *);
#pragma aux startup_copy_name "strcpy_" parm [eax] [edx] modify exact [eax];
extern void startup_uppercase(char *);
#pragma aux startup_uppercase "strupr_" parm [eax] modify exact [eax];
extern char *startup_find(char *, const char *);
#pragma aux startup_find "strstr_" parm [eax] [edx] modify exact [eax];
extern char *startup_strip(char *, const char *);
#pragma aux startup_strip "strtok_" parm [eax] [edx] modify exact [eax];
extern int startup_option_matches(const char *, const char *);
#pragma aux startup_option_matches "stricmp_" parm [eax] [edx] modify exact [eax];

void parse_startup_arguments(char *map_name)
{
    int count, i, option;
    char **argv;
    char *arg;
    unsigned first;

    *map_name = 0;
    count = argument_count;
    argv = argument_vector;
    /* Check each option in table order, even when the map came first. */
    if (count >= 2) {
        for (option = 0; option < 3; ++option) {
            for (i = 1; i < count; ++i) {
                arg = argv[i];
                first = (unsigned char)*arg;
                if (first != '-' && first != '/') {
                    if (!*map_name) {
                        startup_copy_name(map_name, arg);
                        startup_uppercase(map_name);
                        if (startup_find(map_name, map_extension))
                            map_name = startup_strip(map_name, extension_separator);
                    }
                } else if (!startup_option_matches(argv[i] + 1, command_line_options[option])) {
                    switch (option) {
                    case 0:
                        force_video_setup = 1;
                        break;
                    case 1:
                    case 2:
                        print_command_line_help();
                        break;
                    }
                }
            }
        }
    }
}
