extern const char video_newline[], command_line_title[], command_line_format[];
extern const char *command_line_switches[], *command_line_descriptions[];
extern void print_video_text(const char *, ...);
#pragma aux print_video_text parm caller [] modify exact [eax];
extern void exit_runtime(int);
#pragma aux exit_runtime "exit_" modify exact [eax];

void print_command_line_help(void)
{
    short index;
    print_video_text(video_newline);
    print_video_text(command_line_title);
    print_video_text(video_newline);
    for (index = 0; (long)index < 3; ++index)
        print_video_text(command_line_format, command_line_switches[index], command_line_descriptions[index]);
    print_video_text(video_newline);
    exit_runtime(0);
}
