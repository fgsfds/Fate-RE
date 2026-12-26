#include "sprtmpl.h"

/* Removal swaps in the last entry. The next iteration advances even after a swap. */
extern short listed_sprites[1024];
extern int deletesprite(short);

void remove_listed_sprite(short sprite)
{
    short i;
    deletesprite(sprite);
    for (i = 1; i <= moving_sprite_count; i++)
        if (listed_sprites[i] == sprite) {
            listed_sprites[i] = listed_sprites[moving_sprite_count];
            moving_sprite_count--;
        }
}

/* GET_ICON and GET_TYPE read different fields of the same packed array. */
#ifdef FATE_DOS_SHORT_NAMES
#include "lookup.c"
#include "type.c"
#else
#include "lookup_record_value.c"
#include "lookup_type_index.c"
#endif
