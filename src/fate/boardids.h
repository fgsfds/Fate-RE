#ifndef FATE_BOARDIDS_H
#define FATE_BOARDIDS_H

#include "boardini.h"

/* The level loader fills slots 1..15 from the low byte of sprite hitag.
 * Board scripts and the actor scan read the same tables after loading. */
extern signed char current_level;
extern short holding_sprite, held_sprite, held_sprite_type;
extern short board_script_sprites[16];
extern short actor_sprite_index[ACTOR_SLOTS], sprite_actor_index[4096];
extern unsigned char actor_kind[ACTOR_SLOTS];

/* The 501 nine-word tile rows are followed by 501 health words.
 * A raw mode byte can index past the last tile row in board restoration.
 * The flat view keeps those reads inside the same object. */
typedef short ModeTiles[9];
typedef union {
    struct {
        ModeTiles rows[ACTOR_SLOTS];
        short health[ACTOR_SLOTS];
    } fields;
    short words[ACTOR_SLOTS * 10];
} ActorTileStore;
typedef char check_actor_tile_store[sizeof(ActorTileStore) == 10020 ? 1 : -1];
extern ActorTileStore actor_tiles;
extern short right_icon;

#endif
