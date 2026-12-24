/* Keep the three switch tables and the shared return sequences in one
 * Watcom translation unit. The preview, save and main menu functions
 * reuse the register restores at the end of update_menu_selection. */
extern void reset_menu_animation_clock(void);
#pragma aux reset_menu_animation_clock modify exact [eax];
extern unsigned long menu_animation_clock;

void reset_menu_animation_clock(void)
{
    menu_animation_clock = 0;
}

#ifdef FATE_DOS_SHORT_NAMES
#include "menuanim.c"
#include "mkrdraw.c"
#include "menusel.c"
#include "ctile.c"
#include "mnuframe.c"
#include "menuloop.c"
#include "setmenu.c"
#include "savename.c"
#include "svprev.c"
#include "savmenu.c"
#include "cfmact.c"
#include "mainmenu.c"
#else
#include "advance_menu_animation.c"
#include "draw_menu_selection_marker.c"
#include "update_menu_selection.c"
#include "cache_menu_tiles.c"
#include "draw_menu_frame.c"
#include "run_menu_loop.c"
#include "run_settings_menu.c"
#include "edit_save_slot_name.c"
#include "save_slot_preview.c"
#include "save_menus.c"
#include "confirm_menu_action.c"
#include "mainmenu.c"
#endif
