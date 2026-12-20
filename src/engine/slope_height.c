// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Slope heights. See docs/BUILD-SOURCE-REFERENCES.md for sources and ABI. */
#include "slpsqrt.h"

#pragma aux divscale15 =\
    "mov edx, eax",\
    "sar edx, 17",\
    "shl eax, 15",\
    "idiv ebx",\
    parm nomemory [eax][ebx]\
    modify exact [eax edx]\

#pragma aux dmulscale23 =\
    "imul ebx",\
    "xchg esi, eax",\
    "mov ebx, edx",\
    "imul edi",\
    "add eax, esi",\
    "adc edx, ebx",\
    "shrd eax, edx, 23",\
    parm nomemory [eax][ebx][esi][edi]\
    modify exact [eax ebx edx esi]\

extern long finish_slope_height(long);
#pragma aux finish_slope_height aborts parm [eax] modify exact [eax];

/* Watcom needs the two squared deltas live in separate registers at the
 * addition. These bindings emit no instructions. Both products are C. */
extern long squared_x_in_eax(long);
#pragma aux squared_x_in_eax = "" parm [eax] value [eax] modify exact [];
extern long squared_y_in_edx(long);
#pragma aux squared_y_in_edx = "" parm [edx] value [edx] modify exact [];

long getceilzofslope(short sectnum, long dax, long day)
{
    long dx, dy, first, next, length, coefficient;

    if (!(long)(short)(sector[sectnum].ceilingstat & 2))
        return finish_slope_height(sector[sectnum].ceilingz);
    first = sector[sectnum].wallptr;
    next = wall[first].point2;
    dx = wall[next].x - wall[first].x;
    dy = wall[next].y - wall[first].y;
    length = ksqrtasm(squared_x_in_eax(dx * dx) + squared_y_in_edx(dy * dy));
    if (length == 0)
        return finish_slope_height(sector[sectnum].ceilingz);

    coefficient = divscale15(sector[sectnum].ceilingheinum, length);
    dx *= coefficient;
    dy *= coefficient;
    return finish_slope_height(sector[sectnum].ceilingz +
        dmulscale23(dx, day - wall[first].y, -dy, dax - wall[first].x));
}

long getflorzofslope(short sectnum, long dax, long day)
{
    long dx, dy, first, next, length, coefficient;

    if (!(long)(short)(sector[sectnum].floorstat & 2))
        return finish_slope_height(sector[sectnum].floorz);
    first = sector[sectnum].wallptr;
    next = wall[first].point2;
    dx = wall[next].x - wall[first].x;
    dy = wall[next].y - wall[first].y;
    length = ksqrtasm(squared_x_in_eax(dx * dx) + squared_y_in_edx(dy * dy));
    if (length == 0)
        return finish_slope_height(sector[sectnum].floorz);

    coefficient = divscale15(sector[sectnum].floorheinum, length);
    dx *= coefficient;
    dy *= coefficient;
    return finish_slope_height(sector[sectnum].floorz +
        dmulscale23(dx, day - wall[first].y, -dy, dax - wall[first].x));
}

#pragma aux dmulscale3 =\
    "imul ebx",\
    "xchg esi, eax",\
    "mov ebx, edx",\
    "imul edi",\
    "add eax, esi",\
    "adc edx, ebx",\
    "shrd eax, edx, 3",\
    parm nomemory [eax][ebx][esi][edi]\
    modify exact [eax ebx edx esi]\

#pragma aux scale =\
    "imul ebx",\
    "idiv ecx",\
    parm nomemory [eax][ebx][ecx]\
    modify exact [eax edx]\

/* The shared return restores EBP, EDI and ESI and removes the last
 * argument. The caller discards its three saved inputs and two locals. */
extern void drop_combined_locals(void);
#pragma aux drop_combined_locals = "add esp,20" modify exact [];
extern void finish_combined_height(void);
#pragma aux finish_combined_height aborts modify exact [];

void getzsofslope(short sectnum, long dax, long day, long *ceilz, long *florz)
{
    long dx, dy, divisor, cross;
    walltype *wal, *wal2;
    sectortype *sec;

    sec = &sector[sectnum];
    *ceilz = sec->ceilingz;
    *florz = sec->floorz;
    if ((sec->ceilingstat | sec->floorstat) & 2)
    {
        wal = &wall[sec->wallptr];
        wal2 = &wall[wal->point2];
        dx = wal2->x - wal->x;
        dy = wal2->y - wal->y;
        divisor = ksqrtasm(dx * dx + dy * dy) << 5;
        if (divisor == 0)
            goto done;
        cross = dmulscale3(dx, day - wal->y, -dy, dax - wal->x);
        if ((long)(short)(sec->ceilingstat & 2))
            *ceilz += scale(sec->ceilingheinum, cross, divisor);
        if ((long)(short)(sec->floorstat & 2))
            *florz += scale(sec->floorheinum, cross, divisor);
    }
done:
    drop_combined_locals();
    finish_combined_height();
}
