/* Teardown, board selection and the main loop precede the sequence initializer. */
#ifdef FATE_DOS_SHORT_NAMES
#include "shutdown.c"
#include "selmap.c"
#include "gameloop.c"
#else
#include "shutdown.c"
#include "select_map.c"
#include "game_loop.c"
#endif
