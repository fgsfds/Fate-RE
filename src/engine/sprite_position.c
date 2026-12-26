/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman.
 * See BUILDLIC.TXT for license terms. */
#include "bsprite.h"

extern void updatesector(long x, long y, short *sector);
#ifndef FATE_RENDER_UNIT
#pragma aux updatesector modify exact [eax];
#endif
extern int changespritesect(short slot, short sector);
#ifndef FATE_RENDER_UNIT
#pragma aux changespritesect modify exact [eax edx];
#endif

int setsprite(short slot, long x, long y, long z)
{
    short sector;
    sprite[slot].y = y;
    sprite[slot].z = z;
    sector = sprite[slot].sectnum;
    sprite[slot].x = x;
    updatesector(x, y, &sector);
    if (sector < 0)
        return -1;
    if (sector != sprite[slot].sectnum)
        changespritesect(slot, sector);
    return 0;
}
