#ifndef FATE_CRUSH_H
#define FATE_CRUSH_H

#pragma pack(1)
typedef struct {
    short sector;
    long ceiling_z, floor_z, open_z, last_shade_z;
    unsigned char visibility;
    signed char shade, darkest_shade;
    long active, direction, shade_interval;
    long speed, acceleration, x, y;
    long automatic, reopen, restart;
    unsigned char reserved[3];
} Crusher;
typedef struct {
    long enabled, count;
    Crusher entries[16];
} CrusherBank;

typedef struct {
    short wallptr, wallnum;
    long ceiling_z, floor_z;
    char reserved[16];
    signed char floor_shade;
    char reserved2[3];
    unsigned char visibility;
    char reserved3;
    unsigned short lotag;
    char reserved4[4];
} CrusherSector;
typedef struct { long x, y; char reserved[24]; } CrusherWall;
typedef struct {
    long x, y, z;
    short cstat, tile;
    char reserved0[2];
    unsigned char xrepeat;
    char reserved[2];
    unsigned char yrepeat;
    char reserved2[2];
    short sector;
    char remaining[12];
    short lotag;
    char tail[4];
} CrusherSprite;
#pragma pack()

extern CrusherBank crush_banks[25];
extern CrusherSector sector[], *crush_current_sector;
extern CrusherWall wall[];
extern CrusherSprite sprite[];
extern short numsectors;
extern long dispatch_crush_silent;
typedef char check_crusher_size[sizeof(Crusher) == 64 ? 1 : -1];
typedef char check_crusher_bank[sizeof(CrusherBank) == 1032 ? 1 : -1];
typedef char check_saved_crushers[sizeof(crush_banks) == 0x64c8 ? 1 : -1];
typedef char check_sector_size[sizeof(CrusherSector) == 40 ? 1 : -1];
typedef char check_wall_size[sizeof(CrusherWall) == 32 ? 1 : -1];

typedef char check_sprite_size[sizeof(CrusherSprite) == 44 ? 1 : -1];

#endif
