/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT.
 * PRAGMAS.H signed fixed-point product used in visibility calculations. */
#ifndef BUILD_SCALE4_H
#define BUILD_SCALE4_H

extern long mulscale4(long, long);
#pragma aux mulscale4 = \
    "imul ebx" \
    "shrd eax, edx, 4" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

#endif
