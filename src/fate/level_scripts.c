/* Per-frame scripts for boards 5 through 25. Watcom /zm emits the CODE
 * segments in reverse declaration order. Keep empty hooks distinct so
 * each switch arm calls its own public, even when it just returns. */
#include "boardids.h"
#include "bsprite.h"
#include "bgeom.h"

#define BOARD_SPRITE(offset) (*(spritetype *)((char *)sprite + (offset)))

extern void play_sound(int sound, long x, long y, int repeat);
#pragma aux play_sound parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

void update_board_25_script(void) {}
void update_board_24_script(void) {}
void update_board_23_script(void) {}
void update_board_22_script(void) {}
void update_board_21_script(void) {}
void update_board_20_script(void) {}
void update_board_19_script(void) {}
void update_board_18_script(void) {}
void update_board_17_script(void) {}
void update_board_16_script(void) {}
void update_board_15_script(void) {}
void update_board_14_script(void) {}
void update_board_13_script(void) {}
void update_board_12_script(void) {}
void update_board_11_script(void) {}
void update_board_10_script(void) {}
void update_board_9_script(void) {}
void update_board_8_script(void) {}

#ifdef FATE_DOS_SHORT_NAMES
#include "board7.c"
#else
#include "level_script_board_7.c"
#endif

void update_board_6_script(void) {}

#ifdef FATE_DOS_SHORT_NAMES
#include "board5.c"
#else
#include "level_script_board_5.c"
#endif
