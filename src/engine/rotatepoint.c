// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Point rotation from ENGINE.C. See docs/BUILD-SOURCE-REFERENCES.md. */
#include "dmul14.h"

extern short sintable[];

#ifndef FATE_ENGINE_UNIT
/* Watcom shares the stack cleanup with clipinsideboxline. */
extern void finish_rotation(void);
#pragma aux finish_rotation aborts modify exact [eax];
#endif

void rotatepoint(long pivot_x, long pivot_y, long x, long y, short angle,
                 long *out_x, long *out_y)
{
    long cosine = sintable[(angle + 2560) & 2047];
    long sine = sintable[(angle + 2048) & 2047];

    /* Each difference and negation wraps before the signed products. */
    x = (long)((unsigned long)x - (unsigned long)pivot_x);
    y = (long)((unsigned long)y - (unsigned long)pivot_y);
    *out_x = dmulscale14(x, cosine, (long)(0UL - (unsigned long)y), sine)
           + (unsigned long)pivot_x;
    *out_y = dmulscale14(y, cosine, x, sine) + (unsigned long)pivot_y;
#ifndef FATE_ENGINE_UNIT
    finish_rotation();
#endif
}
