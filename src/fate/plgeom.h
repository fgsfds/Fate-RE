/* Shared player motion layouts. Build Engine & Tools, copyright (c)
   1993-1997 Ken Silverman. See BUILDLIC.TXT. */
#ifndef PLAYER_GEOMETRY_H
#define PLAYER_GEOMETRY_H

#pragma pack(1)
typedef struct {
    short wallptr, wallnum;
    long ceilingz, floorz;
    unsigned char before_lotag[22];
    short lotag, hitag, extra;
} PlayerSector;

typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, angle, owner, xvel, yvel, zvel, lotag, hitag, extra;
} PlayerSprite;
#pragma pack()

typedef char player_sector_size[sizeof(PlayerSector)==40 ? 1 : -1];
typedef char player_sprite_size[sizeof(PlayerSprite)==44 ? 1 : -1];

extern volatile PlayerSector activation_sectors[1024];
extern volatile PlayerSprite activation_sprites[4096];
#define SPRITE_AT(at) (*(volatile PlayerSprite *)((volatile unsigned char *)&activation_sprites+(at)))
#define SECTOR_AT(at) (*(volatile PlayerSector *)((volatile unsigned char *)&activation_sectors+(at)))
#endif
