/* Put the map after the line, mode and grid code so Watcom can share
 * the register restore in drawline256 with the rest of the editor. */
#ifdef FATE_DOS_SHORT_NAMES
#include "codehelp.c"
#include "edvideo.c"
#include "screen2d.c"
#else
#include "printscreeninterrupt.c"
#include "editor16.c"
#include "draw_2d_screen.c"
#endif
