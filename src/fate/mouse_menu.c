#include "menuinit.h"
#include "keydata.h"
#include "gameset.h"
#include "bindmenu.h"

extern MenuRecord mouse_records[];
extern MenuRecord *mouse_entries[];
extern MenuRecord mouse_button_records[];
extern MenuRecord *mouse_button_entries[];

void empty_menu_hook(void) {}
int disabled_menu_hook(void) { return 0; }

void initialize_mouse_menus(void)
{
    int index;
    INIT_ENTRIES(index, mouse_entries, mouse_records, 3);
    INIT_ENTRIES(index, mouse_button_entries, mouse_button_records, 3);
}

/* Keep the scaler available to the independent input-link probe. */
#ifdef FATE_DOS_SHORT_NAMES
#include "mouscale.c"
#include "mouseact.c"
#include "mousesen.c"
#include "mousebtn.c"
#include "mouseset.c"
#else
#include "mouse_scale.c"
#include "apply_mouse_button_binding.c"
#include "run_mouse_sensitivity_menu.c"
#include "run_mouse_button_menu.c"
#include "run_mouse_settings.c"
#endif
