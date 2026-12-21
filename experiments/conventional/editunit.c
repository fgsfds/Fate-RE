/* Compile the editor functions in their original order. The 16-color
 * line, grid and screen routines share the return in the first function. */
#include "line256.c"
#include "line16.c"
#include "modes16.c"
#include "clear2d.c"
#include "grid2d.c"
#include "screen2d.c"
