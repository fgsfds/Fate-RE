#ifndef FATE_BINDING_MENU_H
#define FATE_BINDING_MENU_H

#include "menucall.h"

extern long presentation_input(void);
#pragma aux presentation_input modify exact [eax];
extern void draw_menu_frame(unsigned, long, short, const char *, MenuRecord **);
#pragma aux draw_menu_frame parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void format_menu_row(char *, const char *, const char *, const char *);
#pragma aux format_menu_row "format_string_" parm caller [] modify exact [eax];

/* The menu loop and redraw use the same signed background tile in SI.
 * These empty auxiliaries constrain register allocation and emit no code. */
extern void hold_menu_tile(int);
#pragma aux hold_menu_tile = "" parm [esi] modify exact [eax ebx ecx edx];
extern short menu_tile_number(void);
#pragma aux menu_tile_number = "" value [si] modify exact [];
extern int in_eax(int);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern const char *name_in_edx(const char *);
#pragma aux name_in_edx = "" parm [edx] value [edx] modify exact [];
extern const char *name_in_esi(const char *);
#pragma aux name_in_esi = "" parm [esi] value [esi] modify exact [];

#endif
