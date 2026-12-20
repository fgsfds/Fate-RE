// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Adapted from the Build PRAGMAS.H fill and VGA port helpers. */
#ifndef VIEWFILL_H
#define VIEWFILL_H

extern void clearbuf(long, long, unsigned long);
#pragma aux clearbuf = \
    "rep stosd", \
    parm [edi][ecx][eax] \
    modify exact [edi ecx];

#include "bufbyte.h"

extern void koutp(long, long);
#pragma aux koutp = \
    "out dx, al", \
    parm [edx][eax] \
    modify exact [];

extern void koutpw(long, long);
#pragma aux koutpw = \
    "out dx, ax", \
    parm [edx][eax] \
    modify exact [];

#endif
