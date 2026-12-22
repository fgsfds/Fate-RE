// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Build's early 16.16 polygon filler. Each row in smost has room for
 * 21 descending and 21 ascending edge samples. The caller clips the
 * input loops and links their vertices through xb1. */
#define MAXNODESPERLINE 42
#define min(a,b) (((a) < (b)) ? (a) : (b))
#define max(a,b) (((a) > (b)) ? (a) : (b))

extern long xb1[], rx1[], ry1[], ylookup[], xdim, ydim, xyaspect;
extern char chainstat, globalpolytype, pow2char[];
extern long chainplace, frameplace, asm1, asm2, transarea;
extern long globalposx, globalposy, globalx1, globaly2, globalbufplc, globalshade;
extern short *dotp1[], *dotp2[], smost[];

extern void faketimerhandler(void);
extern long setuphlineasm4(long, long);
#pragma aux setuphlineasm4 parm [eax][ebx];
extern long hlineasm4(long, long, long, long, long, long);
#pragma aux hlineasm4 parm [eax][ebx][ecx][edx][esi][edi];

extern long poly_divscale16(long, long);
#pragma aux poly_divscale16 = \
    "mov edx, eax" "sar edx, 16" "shl eax, 16" "idiv ebx" \
    parm nomemory [eax][ebx] modify exact [eax edx];

#ifndef FATE_ENGINE_UNIT
extern long mhline(long, long, long, long, long, long);
#pragma aux mhline parm [eax][ebx][ecx][edx][esi][edi];
extern long mhlineskipmodify(long, long, long, long, long, long);
#pragma aux mhlineskipmodify parm [eax][ebx][ecx][edx][esi][edi];
extern long thline(long, long, long, long, long, long);
#pragma aux thline parm [eax][ebx][ecx][edx][esi][edi];
extern long thlineskipmodify(long, long, long, long, long, long);
#pragma aux thlineskipmodify parm [eax][ebx][ecx][edx][esi][edi];

extern long mulscale16(long, long);
#pragma aux mulscale16 = \
    "imul ebx" "shrd eax, edx, 16" \
    parm nomemory [eax][ebx] modify exact [eax edx];
extern void koutp();
#pragma aux koutp = "out dx, al" parm [edx][eax] modify exact [];

/* The independent object shares the six saved registers with the
 * transmaskvline epilogue. A combined compiler unit can use a C return. */
extern void release_polygon_frame(void);
#pragma aux release_polygon_frame = "add esp,58h" modify exact [];
extern void finish_page(void);
#pragma aux finish_page aborts modify exact [];
#endif

void fillpolygon(long npoints)
{
    long z, zz, x1, y1, x2, y2, miny, maxy, x, y, xinc, cnt;
    long ox, oy, bx, by, bxinc, byinc, xend, p, r, day1, day2;
    short *ptr, *ptr2;

    miny = 0x7fffffff;
    maxy = 0x80000000;
    for (z = npoints - 1; z >= 0; z--) {
        y = ry1[z];
        miny = min(miny, y);
        maxy = max(maxy, y);
    }
    miny >>= 16;
    maxy >>= 16;
    if (miny < 0) miny = 0;
    if (maxy >= ydim) maxy = ydim - 1;

    ptr = smost;
    for (y = miny; y <= maxy; y++) {
        dotp1[y] = ptr;
        dotp2[y] = ptr + (MAXNODESPERLINE >> 1);
        ptr += MAXNODESPERLINE;
    }

    /* Sample the last fractional position in each covered row. */
    for (z = npoints - 1; z >= 0; z--) {
        zz = xb1[z];
        y1 = ry1[z];
        day1 = y1 >> 16;
        y2 = ry1[zz];
        day2 = y2 >> 16;
        if (day1 != day2) {
            x1 = rx1[z];
            x2 = rx1[zz];
            xinc = poly_divscale16(x2 - x1, y2 - y1);
            if (day2 > day1) {
                x1 += mulscale16((day1 << 16) + 65535 - y1, xinc);
                for (y = day1; y < day2; y++) {
                    *dotp2[y]++ = x1 >> 16;
                    x1 += xinc;
                }
            } else {
                x2 += mulscale16((day2 << 16) + 65535 - y2, xinc);
                for (y = day2; y < day1; y++) {
                    *dotp1[y]++ = x2 >> 16;
                    x2 += xinc;
                }
            }
        }
    }

    globalx1 = mulscale16(globalx1, xyaspect);
    globaly2 = mulscale16(globaly2, xyaspect);
    oy = miny + 1 - (ydim >> 1);
    globalposx += oy * globalx1;
    globalposy += oy * globaly2;

    if (chainstat != 0)
        setuphlineasm4(asm1 << 2, asm2 << 2);
    else
        setuphlineasm4(asm1, asm2);

    ptr = smost;
    for (y = miny; y <= maxy; y++) {
        cnt = dotp1[y] - ptr;
        ptr2 = ptr + (MAXNODESPERLINE >> 1);
        for (z = cnt - 1; z >= 0; z--) {
            /* Pair the leftmost remaining crossings, then remove them. */
            day1 = 0;
            day2 = 0;
            for (zz = z; zz > 0; zz--) {
                if (ptr[zz] < ptr[day1]) day1 = zz;
                if (ptr2[zz] < ptr2[day2]) day2 = zz;
            }
            x1 = ptr[day1];
            ptr[day1] = ptr[z];
            x2 = ptr2[day2] - 1;
            ptr2[day2] = ptr2[z];

            if (x1 <= x2) {
                ox = x1 + 1 - (xdim >> 1);
                bx = ox * asm1 + globalposx;
                by = ox * asm2 - globalposy;

                /* Watcom 10.5 needs both comparisons at long width. */
                if ((long)globalpolytype < 1) {
                    if (chainstat != 0) {
                        ox = asm1;
                        asm1 <<= 2;
                        oy = asm2;
                        asm2 <<= 2;
                        r = min(x2 + 1, x1 + 4);
                        p = ylookup[y] + chainplace;
                        while (x1 < r) {
                            koutp(0x3c5, pow2char[x1 & 3]);
                            hlineasm4((x2 - x1) >> 2, -1L, globalshade << 8, by, bx, p + (x1 >> 2));
                            bx += ox;
                            by += oy;
                            x1++;
                        }
                        asm1 = ox;
                        asm2 = oy;
                    } else {
                        p = ylookup[y] + x1 + frameplace;
                        hlineasm4(x2 - x1, -1L, globalshade << 8, by, bx, p);
                    }
                } else {
                    if (chainstat != 0) {
                        bxinc = asm1;
                        asm1 <<= 2;
                        byinc = asm2;
                        asm2 <<= 2;
                        p = ylookup[y] + chainplace;
                        xend = x1 + 3;
                        if (x2 < xend) xend = x2;

                        /* The first call programs the span. Later planes
                         * reuse those settings and advance one column. */
                        if ((long)globalpolytype == 1) {
                            x = x1;
                            if (x <= xend) {
                                koutp(0x3c5, pow2char[x & 3]);
                                mhline(globalbufplc, bx, ((x2 - x) >> 2) << 16, 0L, by, p + (x >> 2));
                                bx += bxinc;
                                by += byinc;
                                x++;
                            }
                            while (x <= xend) {
                                koutp(0x3c5, pow2char[x & 3]);
                                mhlineskipmodify(globalbufplc, bx, ((x2 - x) >> 2) << 16, 0L, by, p + (x >> 2));
                                bx += bxinc;
                                by += byinc;
                                x++;
                            }
                        } else {
                            koutp(0x3ce, 4);
                            x = x1;
                            if (x <= xend) {
                                koutp(0x3c5, pow2char[x & 3]);
                                koutp(0x3cf, x & 3);
                                thline(globalbufplc, bx, ((x2 - x) >> 2) << 16, 0L, by, p + (x >> 2));
                                bx += bxinc;
                                by += byinc;
                                x++;
                            }
                            while (x <= xend) {
                                koutp(0x3c5, pow2char[x & 3]);
                                koutp(0x3cf, x & 3);
                                thlineskipmodify(globalbufplc, bx, ((x2 - x) >> 2) << 16, 0L, by, p + (x >> 2));
                                bx += bxinc;
                                by += byinc;
                                x++;
                            }
                            transarea += x2 - x1;
                        }
                        asm1 = bxinc;
                        asm2 = byinc;
                    } else {
                        p = ylookup[y] + x1 + frameplace;
                        if ((long)globalpolytype == 1)
                            mhline(globalbufplc, bx, (x2 - x1) << 16, 0L, by, p);
                        else {
                            thline(globalbufplc, bx, (x2 - x1) << 16, 0L, by, p);
                            transarea += x2 - x1;
                        }
                    }
                }
            }
        }
        globalposx += globalx1;
        globalposy += globaly2;
        ptr += MAXNODESPERLINE;
    }
    faketimerhandler();
#ifndef FATE_ENGINE_UNIT
    release_polygon_frame();
    finish_page();
#endif
}
