/* Exact movement-list caller at loaded 0x1351a. Local declaration order
 * preserves the original Watcom register allocation and stack slots. */
#include "movement.h"

extern void add_listed_sprite(short);

void move_listed_sprite(short slot, long xvector, long yvector)
{
    short saved_cstat;
    long ceiling_z;
    long ceiling_hit;
    short sector;
    long height;
    long floor_z;
    long floor_hit;
    long x;
    long y;
    long z;
    if ((long)(short)(sprite[slot].lotag & 255) != 100 || sprite[slot].zvel != 0)
        return;
    height = (tilesizy[sprite[slot].picnum] * sprite[slot].yrepeat) << 1;
    x = sprite[slot].x;
    y = sprite[slot].y;
    z = sprite[slot].z;
    sector = sprite[slot].sectnum;
    clipmove(&x, &y, &z, &sector, xvector >> 1, yvector >> 1,
              sprite[slot].clipdist << 1, height, height, 0);
    if (sector >= 0 && sector != sprite[slot].sectnum)
        changespritesect(slot, sector);
    saved_cstat = sprite[slot].cstat;
    sprite[slot].cstat &= ~1;
    getzrange(x, y, z, sector, &ceiling_z, &ceiling_hit, &floor_z, &floor_hit,
                sprite[slot].clipdist << 1, 0);
    sprite[slot].cstat = saved_cstat;
    if (floor_z - height - sprite[slot].z > 0) {
        sprite[slot].xvel = xvector >> 8;
        sprite[slot].yvel = yvector >> 8;
        sprite[slot].zvel = 100;
        sprite[slot].extra |= 0x1000;
        add_listed_sprite(slot);
    }
    sprite[slot].x = x;
    sprite[slot].y = y;
}
