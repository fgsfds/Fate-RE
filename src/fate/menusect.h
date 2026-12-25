// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
#ifndef FATE_MENU_SECTOR_H
#define FATE_MENU_SECTOR_H

/* The moving introduction reads floor height. Saved views use floor shade. */
#pragma pack(1)
typedef struct {
    short first_wall, wall_count;
    long ceiling_z, floor_z;
    unsigned char before_shade[16];
    signed char floorshade;
    unsigned char after_shade[11];
} MenuSector;
#pragma pack()
typedef char CheckMenuSectorStride[sizeof(MenuSector) == 40 ? 1 : -1];
extern MenuSector sector[];

#endif
