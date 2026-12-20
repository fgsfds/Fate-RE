// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Slope heights. See docs/BUILD-SOURCE-REFERENCES.md for sources and ABI. */
#include "slpsqrt.h"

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
