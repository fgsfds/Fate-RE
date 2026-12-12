extern void main_run(void);
#pragma aux main_run modify exact [eax];
extern void log_game_message(const char *, ...);
#pragma aux log_game_message "printf_" parm caller [] modify exact [eax];
extern void exit_after_error(int);
#pragma aux exit_after_error "exit_" modify exact [eax];
extern const char error_newline[];
void report_game_error(const char *message)
{
    main_run();
    log_game_message(message);
    log_game_message(error_newline);
    exit_after_error(0);
}
