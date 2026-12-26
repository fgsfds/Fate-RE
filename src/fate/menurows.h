#ifndef FATE_MENU_ROWS_H
#define FATE_MENU_ROWS_H

#include "menurec.h"

/* Initial menu state. Sliders and toggles get their live values when
 * their dialog opens. The marker is drawn at normal scale. */
#define MENU_ROW(active, type, caption) \
    { active, type, { caption }, { 0 }, 0, 0, 1 }
#define ACTION(caption)   MENU_ROW(1, 0, caption)
#define DISABLED(caption) MENU_ROW(0, 0, caption)
#define TOGGLE(caption)   MENU_ROW(1, 1, caption)
#define SLIDER(caption)   MENU_ROW(1, 2, caption)

#endif
