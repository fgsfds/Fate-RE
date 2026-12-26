#ifndef FATE_BOARDIDS_H
#define FATE_BOARDIDS_H

#include "boardini.h"

/* The level loader fills slots 1..15 from the low byte of sprite hitag.
 * Board scripts and the actor scan read the same tables after loading. */
extern signed char current_level;
extern short board_script_sprites[16];
extern short actor_sprite_index[ACTOR_SLOTS], sprite_actor_index[4096];
extern unsigned char actor_kind[ACTOR_SLOTS];

#endif
