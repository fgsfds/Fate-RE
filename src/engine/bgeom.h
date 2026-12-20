/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT.
 * Shared sector and wall layouts for the 32-bit engine. */
#ifndef BUILD_GEOMETRY_H
#define BUILD_GEOMETRY_H

#pragma pack(1)
typedef struct
{
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat;
    short ceilingpicnum, ceilingheinum;
    signed char ceilingshade;
    char ceilingpal, ceilingxpanning, ceilingypanning;
    short floorpicnum, floorheinum;
    signed char floorshade;
    char floorpal, floorxpanning, floorypanning;
    char visibility, filler;
    short lotag, hitag, extra;
} sectortype;

typedef struct
{
    long x, y;
    short point2, nextwall, nextsector, cstat;
    short picnum, overpicnum;
    signed char shade;
    char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} walltype;
#pragma pack()

typedef char engine_sector_size[sizeof(sectortype) == 40 ? 1 : -1];
typedef char engine_wall_size[sizeof(walltype) == 32 ? 1 : -1];

extern sectortype sector[];
extern walltype wall[];

#endif
