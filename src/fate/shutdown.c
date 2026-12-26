/* Game exit and the runtime cleanup callback share this teardown. */
#include "subsys.h"

extern const char shutdown_message[];
extern void uninitmultiplayers(void), shutdown_game_audio(void), shutdown_cd_audio(void);
extern void shutdown_game_timer(void), restore_keyboard_interrupt(void), uninitengine(void);
extern void uninitgroupfile(void), close_text_archive(void);
extern int printf(const char *, ...);
extern void set_shutdown_video_mode(int);
#pragma aux set_shutdown_video_mode = "int 10h" parm [eax] modify exact [eax];

void main_run(void)
{
    if (shutdown_network) uninitmultiplayers();
    if (shutdown_audio) shutdown_game_audio();
    if (shutdown_cd) shutdown_cd_audio();
    if (shutdown_timer) shutdown_game_timer();
    if (shutdown_keyboard) restore_keyboard_interrupt();
    if (shutdown_video) {
        uninitengine();
        set_shutdown_video_mode(3);
        printf(shutdown_message);
    }
    if (shutdown_group) uninitgroupfile();
    if (shutdown_text) close_text_archive();
    shutdown_network = 0;
    shutdown_audio = 0;
    shutdown_cd = 0;
    shutdown_timer = 0;
    shutdown_keyboard = 0;
    shutdown_video = 0;
    shutdown_group = 0;
    shutdown_text = 0;
}
