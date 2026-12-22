// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

extern long chainplace, frameplace, ylookup[], lastx[], viewoffset;
extern long globalhoriz, horizycent, *horizlookup2;
extern long globalzd, globalx1, globalx2, globaly1, globaly2;
extern long globalxpanning, globalypanning, globalshade, globvis;
extern long asm1, asm2;
extern char chainstat, pow2char[];

#ifndef FATE_ENGINE_UNIT
extern void wallfront_return(void);
#pragma aux wallfront_return aborts modify exact [];
#endif
extern long setuphlineasm4(long, long);
#pragma aux setuphlineasm4 parm [eax] [ebx];
extern long hlineasm4(long, long, long, long, long, long);
#pragma aux hlineasm4 parm [eax] [ebx] [ecx] [edx] [esi] [edi];
extern long getpalookup(long, long);
/* BUILD's signed fixed-point operations and sequencer port. */
extern long mulscale8(long, long);
#pragma aux mulscale8 = "imul ebx" "shrd eax, edx, 8" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long mulscale10(long, long);
#pragma aux mulscale10 = "imul ebx" "shrd eax, edx, 10" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long mulscale18(long, long);
#pragma aux mulscale18 = "imul ebx" "shrd eax, edx, 18" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long klabs(long);
#pragma aux klabs = "test eax, eax" "jns positive" "neg eax" "positive:" \
    parm nomemory [eax] value [eax] modify exact [eax];
extern void hline_out(long, long);
#pragma aux hline_out = "out dx, al" parm [edx] [eax] modify exact [];

/* One textured horizontal span. The three exits use the 40-byte
 * cleanup shared with wallfront and prepwall. */
void hline(long right, long row)
{
    long left, x, y, step_x, step_y, distance, dest, shade;

    left = lastx[row];
    if (left > right)
        goto done;
    distance = mulscale10(globalzd, horizlookup2[row - globalhoriz + horizycent]);
    asm1 = mulscale8(globalx1, distance);
    asm2 = mulscale8(globaly2, distance);

    if (chainstat == 0) {
        hlineasm4(right - left, 0L,
            getpalookup(mulscale18(klabs(distance), globvis), globalshade) << 8,
            mulscale8(globaly2 * left + globalx2, distance) + globalypanning,
            mulscale8(globalx1 * left + globaly1, distance) + globalxpanning,
            ylookup[row] + left + frameplace + viewoffset);
        goto done;
    }

    /* Draw one interleaved span per VGA plane. */
    x = mulscale8(globalx1 * left + globaly1, distance) + globalxpanning;
    y = mulscale8(globaly2 * left + globalx2, distance) + globalypanning;
    shade = getpalookup(mulscale18(klabs(distance), globvis), globalshade) << 8;
    step_x = asm1;
    asm1 = (unsigned long)asm1 << 2;
    step_y = asm2;
    asm2 = (unsigned long)asm2 << 2;
    distance = right + 1 < left + 4 ? right + 1 : left + 4;
    dest = ylookup[row] + chainplace;
    setuphlineasm4(asm1, asm2);
    while (left < distance) {
        hline_out(0x3c5, pow2char[(left + viewoffset) & 3]);
        hlineasm4((right - left) >> 2, -1L, shade, y, x,
                  dest + ((left + viewoffset) >> 2));
        x += step_x;
        y += step_y;
        left++;
    }
done:
#ifdef FATE_ENGINE_UNIT
    return;
#else
    wallfront_return();
#endif
}
