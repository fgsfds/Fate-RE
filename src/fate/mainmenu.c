// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// See ../engine/BUILDLIC.TXT.
/* The clock advances in the timer callback. Preserve the two snapshots
 * across the menu and return through the shared selection epilogue. */
#include "menurec.h"

extern long menu_saved_tick;

extern long game_in_progress, menu_dispatch_active, loaded_game_ready;
extern unsigned main_menu_selection;
extern short new_game_requested, difficulty_divisor;
extern const long small_text_character_widths[3];
extern const unsigned char main_menu_title[], loading_caption[];
extern MenuRecord *main_entries[], *pause_entries[];

extern int run_options_menu(void), confirm_menu_action(void);
extern int run_help_menu(void);
extern int new_game_disabled(void), run_difficulty_menu(void);
extern void preload_game_tiles(void);
#pragma aux run_options_menu modify exact [eax];
#pragma aux confirm_menu_action modify exact [eax];

#pragma aux run_help_menu modify exact [eax];
#pragma aux new_game_disabled modify exact [eax];
#pragma aux run_difficulty_menu modify exact [eax];
#pragma aux preload_game_tiles modify exact [eax];
extern void menu_clearview(int colour);
#pragma aux menu_clearview "clearview_" parm [eax] modify exact [eax];

extern void draw_menu_text(long,long,long,const unsigned char *,int);
#pragma aux draw_menu_text parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern long main_clock_in_edi(long);
#pragma aux main_clock_in_edi = "" parm [edi] value [edi] modify exact [];
extern long main_flag_in_eax(long);
#pragma aux main_flag_in_eax = "" parm [eax] value [eax] modify exact [];

int dispatch_main_menu(void);
#pragma aux dispatch_main_menu modify exact [eax];

int dispatch_main_menu(void)
{
    int result, accepted;
    long saved_clock, saved_tick;
    result = 1;
    saved_clock = main_clock_in_edi(totalclock);
    saved_tick = menu_saved_tick;

    reset_menu_animation_clock();
    menu_animation_clock = 0;
    cache_menu_tiles();
    if (game_in_progress)
        main_menu_selection = 1;
    else
        main_menu_selection = 0;
    while (menu_dispatch_active) {
        if (!game_in_progress)
            accepted = run_menu_loop(&main_menu_selection,8,0x820,(const char *)main_menu_title,main_entries);
        else
            accepted = run_menu_loop(&main_menu_selection,8,0x820,(const char *)main_menu_title,pause_entries);
        if (!accepted)
            goto cancelled;
        switch (main_menu_selection) {
        case 0:
            new_game_requested = 1;
            if (main_flag_in_eax(game_in_progress) && !confirm_menu_action())
                break;
            if (new_game_disabled() > 0) {
            successful:
                result = 1;
                goto done;
            }
            if (run_difficulty_menu()) {
                menu_clearview(0);
                result = 1;
                rotatesprite(160L<<16,100L<<16,65536L,0,0x9a1,0,0,2,
                             0,0,presentation_width-1,presentation_height-1);
                draw_menu_text(160-((long)((unsigned long)small_text_character_widths[1]*7U)>>1),
                               78,-1,loading_caption,1);
                nextpage();
            preload:
                preload_game_tiles();
                goto done;
            }
            break;
        case 1: run_options_menu(); break;
        case 2:
            if (game_in_progress && !confirm_menu_action())
                break;
            if (run_load_game_menu() == -1)
                break;
            result = 1;
            loaded_game_ready = result;
            difficulty_divisor = 2;
            goto preload;
        case 3: run_save_game_menu(); break;
        case 4: run_help_menu(); break;
        case 5:
        case 6:
            if (game_in_progress)
                goto successful;
            /* Keep the clock in EDI on the resume path. Watcom would
             * otherwise fold this test into the cancel path below. */
            saved_clock = main_clock_in_edi(saved_clock);
            goto clear_result;
        case 7:
            if (confirm_menu_action()) {
                result = 0;
                menu_dispatch_active = 0;
                game_in_progress = 0;
                menu_loop_state = 0;
                goto done;
            }
            break;
        }
    }
    goto done;
cancelled:
    if (game_in_progress)
        goto successful;
clear_result:
    result = 0;
done:
    totalclock = saved_clock;
    menu_saved_tick = saved_tick;
    return result;
}
