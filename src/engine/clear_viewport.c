// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Clear the active viewport. See docs/BUILD-SOURCE-REFERENCES.md. */
#include "viewfill.h"

extern long qsetmode, stereofps, windowx2, windowx1, windowy1, windowy2;
extern long ylookup[], chainplace, frameplace;
extern unsigned long screen;
extern char chainstat, pow2char[];
#ifndef FATE_RENDER_UNIT
extern void clearview_restore(void);
#pragma aux clearview_restore aborts modify exact [];
#endif
extern void faketimerhandler(void);
#pragma aux faketimerhandler modify exact [];

void clearview(unsigned long dacol)
{
    long p, y, x1, x2, dx;
    char *ptr;

    if (qsetmode != 200)
        goto done;

    dx = windowx2 - windowx1 + 1;
    dacol += dacol << 8;
    dacol += dacol << 16;
    if (stereofps != 0)
    {
        p = screen + ylookup[windowy1] + windowx1;
        for (y = windowy1; y <= windowy2; y++)
        {
            clearbufbyte(p, dx, dacol);
            clearbufbyte(p + 65536, dx, dacol);
            p += ylookup[1];
        }
        goto timer;
    }
    if (chainstat != 0)
    {
        /* Mask partial groups of four pixels at the viewport edges. */
        x1 = windowx1;
        x2 = windowx2 + 1;
        outp(0x3c4, vga_index(2));
        if ((x1 & 3) != 0)
        {
            outp(0x3c5, 0x10 - pow2char[x1 & 3]);
            ptr = (char *)(chainplace + (x1 >> 2));
            for (y = windowy1; y <= windowy2; y++)
                ptr[ylookup[y]] = (char)dacol;
        }
        if ((x2 & 3) != 0)
        {
            outp(0x3c5, pow2char[x2 & 3] - 1);
            ptr = (char *)(chainplace + (x2 >> 2));
            for (y = windowy1; y <= windowy2; y++)
                ptr[ylookup[y]] = (char)dacol;
        }
        x1 = (x1 + 3) >> 2;
        x2 = x2 >> 2;
        if (x1 < x2)
        {
            outp(0x3c5, vga_index(0xf));
            dx = x2 - x1;
            p = chainplace + ylookup[windowy1] + x1;
            for (y = windowy1; y <= windowy2; y++)
            {
                clearbufbyte(p, dx, dacol);
                p += ylookup[1];
            }
        }
    }
    else
    {
        p = frameplace + ylookup[windowy1] + windowx1;
        for (y = windowy1; y <= windowy2; y++)
        {
            clearbufbyte(p, dx, dacol);
            p += ylookup[1];
        }
    }
timer:
    faketimerhandler();
done:
#ifdef FATE_RENDER_UNIT
    return;
#else
    clearview_restore();
#endif
}
