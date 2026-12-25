// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Portal traversal from ENGINE.C with the earlier lintersect path.
 * See docs/BUILD-SOURCE-REFERENCES.md. */
#include "bgeom.h"

extern short clipsectorlist[];
extern int lintersect(long, long, long, long, long, long, long, long, long, long,
                      long *, long *, long *);
extern void getzsofslope(short, long, long, long *, long *);

#ifdef FATE_MOVEMENT_UNIT
/* Keep the result in EAX while Watcom shares the return in copytilepiece. */
extern int visibility_result(int);
#pragma aux visibility_result = parm [eax] value [eax] modify exact [];
#else
/* The return in copytilepiece pops the three preserved registers and
   the last four arguments. Drop the local frame before jumping there. */
extern int finish_visibility(int);
#pragma aux finish_visibility aborts parm [eax] modify exact [eax];
extern int drop_visibility_frame(int);
#pragma aux drop_visibility_frame = "add esp,44" parm [eax] value [eax] modify exact [];
#endif

/* Keep the word mask and the two signed products in their original registers. */
extern unsigned short visibility_flags(unsigned short);
#pragma aux visibility_flags = "" parm [ax] value [ax] modify exact [];
extern long visibility_blocked_flag(long);
#pragma aux visibility_blocked_flag = "" parm [eax] value [eax] modify exact [];
extern long in_ebx(long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern long in_edi(long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern walltype *in_eax(walltype *);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];

int cansee(long x1, long y1, long z1, short sect1,
           long x2, long y2, long z2, short sect2)
{
    int visible;
    sectortype *sec;
    walltype *wal, *wal2;
    long i, count, next, x, y, z, ceiling, floor, room, cursor, length;

    if (x1 == x2 && y1 == y2) {
        visible = (sect1 == sect2);
        goto done;
    }

    clipsectorlist[0] = sect1;
    length = 1;
    for (cursor = 0; cursor < length; cursor++) {
        room = clipsectorlist[cursor];
        sec = &sector[room];
        for (count = sec->wallnum, wal = &wall[sec->wallptr]; count > 0; count--, wal++) {
            unsigned long ox, oy, dx;
            long left, right;
            unsigned short flags;

            /* Compare the signed low halves of two wrapped products. */
            wal2 = in_eax(&wall[wal->point2]);
            oy = in_edx(y1);
            ox = in_ebx(x1);
            dx = wal->x - ox;
            left = in_edi((long)((wal2->y - oy) * dx));
            right = (long)((wal2->x - ox) * (wal->y - oy));
            if (left < right)
                continue;
            if (!lintersect(x1, y1, z1, x2, y2, z2, wal->x, wal->y,
                            wal2->x, wal2->y, &x, &y, &z))
                continue;

            next = wal->nextsector;
            if (next < 0)
                goto blocked;
            flags = visibility_flags(wal->cstat);
            if (visibility_blocked_flag((short)visibility_flags(flags & 32)))
                goto blocked;

            /* The crossing must be strictly inside both vertical openings. */
            getzsofslope((short)room, x, y, &ceiling, &floor);
            if (z <= ceiling || z >= floor)
                goto blocked;
            getzsofslope((short)next, x, y, &ceiling, &floor);
            if (z <= ceiling || z >= floor)
                goto blocked;

            for (i = length - 1; i >= 0; i--)
                if (clipsectorlist[i] == next)
                    break;
            if (i < 0)
                clipsectorlist[length++] = next;
        }
    }
    for (i = length - 1; i >= 0; i--) {
        if (clipsectorlist[i] == sect2) {
            visible = 1;
            goto done;
        }
    }
blocked:
    visible = 0;
done:
#ifdef FATE_MOVEMENT_UNIT
    return visibility_result(visible);
#else
    return finish_visibility(drop_visibility_frame(visible));
#endif
}
