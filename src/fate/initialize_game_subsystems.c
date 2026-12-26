#include "subsys.h"

#ifdef FATE_DOS_SHORT_NAMES
#include "pretiles.c"
#else
#include "preload_game_tiles.c"
#endif

extern unsigned char network_enabled, network_settings;
extern short pskyoff[], pskybits_fate;

#pragma data_seg("CONST", "DATA")
const char art_archive_filename[] = "tiles000.art";
const char slime_allocation_error[] = "Not enough memory for slime!";
#pragma data_seg()

extern void load_sound_archive(void), initialize_sound_slots(void), reset_mouse_driver(void);
#pragma aux load_sound_archive modify exact [eax];
#pragma aux initialize_sound_slots modify exact [eax];
#pragma aux reset_mouse_driver modify exact [eax];

extern void initialize_video_console(void), print_video_settings_help(void), restore_text_video_mode(void);
#pragma aux initialize_video_console modify exact [eax];
#pragma aux print_video_settings_help modify exact [eax];
#pragma aux restore_text_video_mode modify exact [eax ecx];

/* With descriptor zero the video routines open the file themselves.
 * Neither consumes an incoming seek result in EDX on this path. */
extern int load_default_video_settings(int);
#pragma aux load_default_video_settings "load_video_settings_" parm [eax] modify exact [eax];
extern int save_default_video_settings(int);
#pragma aux save_default_video_settings "save_video_settings_" parm [eax] modify exact [eax];

extern void install_keyboard_interrupt(void), initialize_game_timer(void);
#pragma aux install_keyboard_interrupt modify exact [eax];
#pragma aux initialize_game_timer modify exact [eax ecx];

extern void initialize_network(unsigned char, unsigned char, unsigned char);
#pragma aux initialize_network modify exact [eax ebx edx edi gs];
extern void initialize_game_audio(void);
#pragma aux initialize_game_audio modify exact [eax];
extern long load_art_files(const char *);
#pragma aux load_art_files modify exact [eax ebx];
extern int allocate_permanent_tile(int, int, int);
#pragma aux allocate_permanent_tile modify exact [eax];
extern void report_game_error(const char *);
#pragma aux report_game_error modify exact [eax];

extern int open_text_archive(void);
extern void initialize_ripple_tables(void);
#pragma aux open_text_archive modify exact [eax];
#pragma aux initialize_ripple_tables modify exact [eax];

void initialize_game_subsystems(void);
#pragma aux initialize_game_subsystems modify exact [eax edi gs];

void initialize_game_subsystems(void)
{
    load_sound_archive();
    initialize_sound_slots();
    reset_mouse_driver();
    initialize_video_console();
    load_default_video_settings(0);
    save_default_video_settings(0);
    print_video_settings_help();
    restore_text_video_mode();

    shutdown_video = 1;
    install_keyboard_interrupt();
    shutdown_keyboard = 1;
    initialize_game_timer();
    shutdown_timer = 1;

    initialize_network(network_enabled, network_settings, 0);
    shutdown_network = 1;
    initialize_game_audio();
    shutdown_audio = 1;

    pskyoff[0] = 0;
    pskyoff[1] = 0;
    pskybits_fate = 1;
    load_art_files(art_archive_filename);

    if (!allocate_permanent_tile(0x122, 0x80, 0x80))
        report_game_error(slime_allocation_error);

    shutdown_cd = 0;
    open_text_archive();
    shutdown_text = 1;
    initialize_ripple_tables();
}
