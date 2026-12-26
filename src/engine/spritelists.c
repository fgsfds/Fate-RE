// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// Adapted from the pinned historical ENGINE.C.
// Keep the original order from free-list setup through sector and status changes.
#include "initspr.c"
#include "insert.c"

#ifdef FATE_RENDER_UNIT
#define sector_delete_failed(value) (value)
#define status_delete_failed(value) (value)
#define deleted_sector() 0
#define deleted_status() 0
#else
extern int sector_delete_failed(int);
#pragma aux sector_delete_failed "shared_graphics_epilogue_" parm [eax] aborts modify exact [];
extern int status_delete_failed(int);
#pragma aux status_delete_failed "shared_graphics_epilogue_" parm [eax] aborts modify exact [];
extern void finish_sector_delete(int);
#pragma aux finish_sector_delete "shared_graphics_epilogue_" parm [eax] aborts modify exact [];
extern void finish_status_delete(int);
#pragma aux finish_status_delete "shared_graphics_epilogue_" parm [eax] aborts modify exact [];
/* Both exits restore the caller's registers and return zero in EAX. */
#define deleted_sector() (finish_sector_delete(0), 0)
#define deleted_status() (finish_status_delete(0), 0)
#endif

int deletespritesect(short), deletespritestat(short);

int deletesprite(short spritenum)
{
    deletespritestat(spritenum);
    return deletespritesect(spritenum);
}

int deletespritesect(short deleteme)
{
    if ((long)sprite[deleteme].sectnum == MAXSECTORS)
        return sector_delete_failed(-1);

    if (headspritesect[sprite[deleteme].sectnum] == deleteme)
        headspritesect[sprite[deleteme].sectnum] = nextspritesect[deleteme];

    if (prevspritesect[deleteme] >= 0) nextspritesect[prevspritesect[deleteme]] = nextspritesect[deleteme];
    if (nextspritesect[deleteme] >= 0) prevspritesect[nextspritesect[deleteme]] = prevspritesect[deleteme];

    if (headspritesect[MAXSECTORS] >= 0) prevspritesect[headspritesect[MAXSECTORS]] = deleteme;
    prevspritesect[deleteme] = -1;
    nextspritesect[deleteme] = headspritesect[MAXSECTORS];
    headspritesect[MAXSECTORS] = deleteme;

    sprite[deleteme].sectnum = MAXSECTORS;
    return deleted_sector();
}

int deletespritestat(short deleteme)
{
    if ((long)sprite[deleteme].statnum == MAXSTATUS)
        return status_delete_failed(-1);

    if (headspritestat[sprite[deleteme].statnum] == deleteme)
        headspritestat[sprite[deleteme].statnum] = nextspritestat[deleteme];

    if (prevspritestat[deleteme] >= 0) nextspritestat[prevspritestat[deleteme]] = nextspritestat[deleteme];
    if (nextspritestat[deleteme] >= 0) prevspritestat[nextspritestat[deleteme]] = prevspritestat[deleteme];

    if (headspritestat[MAXSTATUS] >= 0) prevspritestat[headspritestat[MAXSTATUS]] = deleteme;
    prevspritestat[deleteme] = -1;
    nextspritestat[deleteme] = headspritestat[MAXSTATUS];
    headspritestat[MAXSTATUS] = deleteme;

    sprite[deleteme].statnum = MAXSTATUS;
    return deleted_status();
}

#undef MAXSECTORS
#undef MAXSTATUS
#include "sprchang.c"
