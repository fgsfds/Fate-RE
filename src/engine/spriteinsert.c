// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// Adapted from the pinned historical ENGINE.C.
// The renderer shares its own register restore. In the standalone object
// distinct return paths name the same external tail through OMF fixups.
#include "bsprite.h"

#ifdef FATE_RENDER_UNIT
#define free_slot(value) (value)
#define inserted_in_sector(value) (value)
#define sector_insert_failed(value) (value)
#define inserted_in_status(value) (value)
#define status_insert_failed(value) (value)
#else
extern int inserted_in_sector(int);
#pragma aux inserted_in_sector "shared_graphics_epilogue_" parm [eax] aborts modify exact [];
extern int sector_insert_failed(int);
#pragma aux sector_insert_failed "shared_graphics_epilogue_" parm [eax] aborts modify exact [];
extern int inserted_in_status(int);
#pragma aux inserted_in_status "shared_graphics_epilogue_" parm [eax] aborts modify exact [];
extern int status_insert_failed(int);
#pragma aux status_insert_failed "shared_graphics_epilogue_" parm [eax] aborts modify exact [];

extern short free_slot(short);
#pragma aux free_slot = parm [bx] value [bx] modify exact [];
#endif

int insertspritesect(short sectnum);
int insertspritestat(short statnum);

int insertsprite(short sectnum, short statnum)
{
    insertspritestat(statnum);
    return insertspritesect(sectnum);
}

int insertspritesect(short sectnum)
{
    short blanktouse;
    if (((long)sectnum >= MAXSECTORS) || (headspritesect[MAXSECTORS] == -1))
        return sector_insert_failed(-1);
    blanktouse = free_slot(headspritesect[MAXSECTORS]);
    headspritesect[MAXSECTORS] = nextspritesect[blanktouse];
    if (headspritesect[MAXSECTORS] >= 0)
        prevspritesect[headspritesect[MAXSECTORS]] = -1;
    prevspritesect[blanktouse] = -1;
    nextspritesect[blanktouse] = headspritesect[sectnum];
    if (headspritesect[sectnum] >= 0)
        prevspritesect[headspritesect[sectnum]] = blanktouse;
    headspritesect[sectnum] = blanktouse;
    sprite[blanktouse].sectnum = sectnum;
    return inserted_in_sector(blanktouse);
}

int insertspritestat(short statnum)
{
    short blanktouse;
    if (((long)statnum >= MAXSTATUS) || (headspritestat[MAXSTATUS] == -1))
        return status_insert_failed(-1);
    blanktouse = free_slot(headspritestat[MAXSTATUS]);
    headspritestat[MAXSTATUS] = nextspritestat[blanktouse];
    if (headspritestat[MAXSTATUS] >= 0)
        prevspritestat[headspritestat[MAXSTATUS]] = -1;
    prevspritestat[blanktouse] = -1;
    nextspritestat[blanktouse] = headspritestat[statnum];
    if (headspritestat[statnum] >= 0)
        prevspritestat[headspritestat[statnum]] = blanktouse;
    headspritestat[statnum] = blanktouse;
    sprite[blanktouse].statnum = statnum;
    return inserted_in_status(blanktouse);
}
