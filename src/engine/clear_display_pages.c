// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Clear all display pages. See docs/BUILD-SOURCE-REFERENCES.md. */
#include "viewfill.h"

extern long qsetmode, stereofps, frameplace;
extern unsigned long screen;
extern long ooption0, display_page_bytes, numpages, xdim, ydim;
extern char video_backend;
#ifndef FATE_RENDER_UNIT
extern void shared_graphics_epilogue(void);
#pragma aux shared_graphics_epilogue aborts modify exact [];
#endif
extern void faketimerhandler(void);
#pragma aux faketimerhandler modify exact [];
extern void setactivepage(long);
#pragma aux setactivepage parm [eax] modify exact [eax edx];

void clearallviews(unsigned long dacol)
{
    long i;

    if (qsetmode != 200)
        goto done;
    dacol += dacol << 8;
    dacol += dacol << 16;

    if (stereofps != 0)
    {
        if (ooption0 == 6)
        {
            for (i = 0; i < 4; i++)
            {
                outpw(0x3d4, 0x35 + (i << 8));
                clearbuf(0xa0000, 65536 >> 2, 0L);
            }
        }
        clearbuf(screen, 128000L >> 2, dacol);
    }
    else
    {
        switch (video_backend)
        {
        case 0:
            outpw(0x3c4, 0x0f02);
            clearbuf(0xa0000, 65536L >> 2, 0L);
            break;
        case 1:
            for (i = 0; i < numpages; i++)
            {
                setactivepage(i);
                clearbufbyte(frameplace, display_page_bytes, 0L);
            }
            /* Fall through to clear the last active frame. */
        case 2:
            clearbuf(frameplace, (xdim * ydim) >> 2, 0L);
            break;
        case 3:
            for (i = 0; i < 4; i++)
            {
                outp(0x3cd, vga_index(i));
                clearbuf(0xa0000, 16000L, 0L);
            }
            break;
        case 4:
            for (i = 0; i < 4; i++)
            {
                outpw(0x3ce, 9 + (i << 12));
                clearbuf(0xa0000, 16000L, 0L);
            }
            break;
        case 5:
            for (i = 0; i < 4; i++)
            {
                outpw(0x3d4, 0x35 + (i << 8));
                clearbuf(0xa0000, 16000L, 0L);
            }
            break;
        case 6:
        case 7:
            break;
        }
    }
    faketimerhandler();
done:
#ifdef FATE_RENDER_UNIT
    return;
#else
    shared_graphics_epilogue();
#endif
}
