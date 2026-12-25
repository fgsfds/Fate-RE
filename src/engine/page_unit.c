/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman.
 * See BUILDLIC.TXT. Both callers share the seven-byte column return.
 * WCC aligns the page switch immediately after video shutdown. */
#define FATE_ENGINE_UNIT
#include "transcol.c"
#undef min
#undef max
#include "vidshut.c"

extern unsigned long screen;
extern void select_vesa_draw_page(long);
extern void koutp();
#pragma aux koutp = "out dx,al" parm [edx][eax] modify exact [];

#define nextpage nextpage_return
#include "pgshow.c"
