// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Slope heights. See docs/BUILD-SOURCE-REFERENCES.md for sources and ABI. */
#ifndef SLOPE_SQRT_H
#define SLOPE_SQRT_H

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
#pragma pack(4)
extern sectortype sector[];
extern walltype wall[];
extern unsigned short sqrtable[];

#pragma aux ksqrtasm = \
    "test eax, eax",\
    "jns skipnegate",\
    "neg eax",\
    "skipnegate: bsr ecx, eax",\
    "cmp cl, 11",\
    "jge short over2048",\
    "movzx eax, word ptr sqrtable[eax*2]",\
    "jmp short end",\
    "over2048: sub cl, 9",\
    "and cl, 0xfe",\
    "sar eax, cl",\
    "movzx eax, word ptr sqrtable[eax*2]",\
    "sar cl, 1",\
    "shl eax, cl",\
    "end: sar eax, 10",\
    parm nomemory [eax]\
    modify exact [eax ebx ecx edx]\

#endif
