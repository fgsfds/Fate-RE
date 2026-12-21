/* Order the two original wall scans before EGA text. Watcom 10.0a
 * can then generate the shared stack cleanup and return itself. */
#define FATE_WALL_UNIT
#include "wcols.c"
#include "text16.c"
