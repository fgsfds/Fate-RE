/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT.
 * Shared sprite layout for the 32-bit engine. */
#ifndef BUILD_SPRITE_H
#define BUILD_SPRITE_H

#pragma pack(1)
typedef struct
{
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    char pal, clipdist, filler;
    unsigned char xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum;
    short ang, owner, xvel, yvel, zvel;
    short lotag, hitag, extra;
} spritetype;
#pragma pack()

typedef char engine_sprite_size[sizeof(spritetype) == 44 ? 1 : -1];

extern spritetype sprite[];

#endif
