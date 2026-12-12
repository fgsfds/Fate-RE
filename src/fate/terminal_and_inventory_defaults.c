/* Board and inventory defaults in their initialized storage order. */
#include "terminal.h"

/* Board saving and animation both read this count. */
long animatecnt = 0;
long main_finished = 0;
short release_timer = 0;
short reserved_timer_word = 0;
short inventory_scroll = 68;
short button_latch = 0;
unsigned short item_groups[48] = {
    0, 644, 645, 0, 643, 0, 646, 671, 0,
    394, 396, 395, 388, 0, 0, 399, 0,
    394, 388, 0, 389, 402, 0, 401, 0,
    474, 458, 511, 442, 0, 490, 527, 0
};

/* The first X of -1 ends a board's list. Remaining records are zero. */
#define TERMINAL(x, y, dx, dy, board, entry) { x, y, dx, dy, board, { 0 }, entry, 0 }
#define END_TERMINALS { -1 }
#define EMPTY_BOARD { END_TERMINALS }

Terminal teleport_terminals[26][6] = {
    { TERMINAL(24704, 20992, -25587, -1966, 1, 1583), END_TERMINALS },
    { TERMINAL(-12158, 2916, -3011, 23545, 2, 4), END_TERMINALS },
    { TERMINAL(109, 26796, 38589, 19390, 0, 177), END_TERMINALS },
    EMPTY_BOARD,
    { TERMINAL(-3328, 14336, -39680, 6144, 5, 512), END_TERMINALS },
    { TERMINAL(-40448, 6144, -960, 14336, 4, 512),
      TERMINAL(30459, -22010, 30459, -22010, 5, 100), END_TERMINALS },
    { TERMINAL(-2176, 2432, 12576, 38272, 7, 1052), END_TERMINALS },
    { TERMINAL(12544, 36736, -2176, 896, 6, 1018),
      TERMINAL(6080, 26176, -14039, 13239, 4, 880), END_TERMINALS },
    EMPTY_BOARD, EMPTY_BOARD, EMPTY_BOARD, EMPTY_BOARD,
    EMPTY_BOARD, EMPTY_BOARD, EMPTY_BOARD, EMPTY_BOARD,
    EMPTY_BOARD, EMPTY_BOARD, EMPTY_BOARD, EMPTY_BOARD,
    EMPTY_BOARD, EMPTY_BOARD, EMPTY_BOARD, EMPTY_BOARD,
    EMPTY_BOARD,
    { TERMINAL(28710, 29546, -6408, 17659, 4, 9), END_TERMINALS }
};

short inventory_override = 0;
short previous_override = -1;
unsigned long saved_status_right = 1000;
