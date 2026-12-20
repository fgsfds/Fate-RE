/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT.
 * PRAGMAS.H adds both signed products before the 14-bit shift. */
#ifndef BUILD_DMUL14_H
#define BUILD_DMUL14_H

extern long dmulscale14(long, long, long, long);
#pragma aux dmulscale14 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 14" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

#endif
