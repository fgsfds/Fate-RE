// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Wall projection. See docs/BUILD-SOURCE-REFERENCES.md for sources and ABI. */
#pragma pack(1)

typedef struct
{
    long x, y;
    short point2, nextwall, nextsector, cstat;
    short picnum, overpicnum;
    signed char shade;
    char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} walltype;

extern long rx1[], ry1[], rx2[], ry2[], xb1[], xb2[];
extern long halfxdimen, xdimen, xdimscale, swall[], lwall[];

/* BUILD uses the signed 64-bit product before shifting. */
extern long mulscale2(long, long);
#pragma aux mulscale2 = "imul ebx" "shrd eax, edx, 2" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long mulscale5(long, long);
#pragma aux mulscale5 = "imul ebx" "shrd eax, edx, 5" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long mulscale11(long, long);
#pragma aux mulscale11 = "imul ebx" "shrd eax, edx, 11" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long mulscale16(long, long);
#pragma aux mulscale16 = "imul ebx" "shrd eax, edx, 16" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long mulscale18(long, long);
#pragma aux mulscale18 = "imul ebx" "shrd eax, edx, 18" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long mulscale19(long, long);
#pragma aux mulscale19 = "imul ebx" "shrd eax, edx, 19" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long mulscale21(long, long);
#pragma aux mulscale21 = "imul ebx" "shrd eax, edx, 21" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long divscale12(long, long);
#pragma aux divscale12 = "mov edx, eax" "sar edx, 20" "shl eax, 12" "idiv ebx" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];

/* Both exits use the renderer's shared 40-byte frame cleanup. */
extern void wallfront_return(void);
#pragma aux wallfront_return aborts modify exact [];

void prepwall(long scan, walltype *wall)
{
    long midpoint, texture, previous, base_scale, scale_step, x;
    long numerator_step, numerator, denominator_step, denominator, repeat;

    repeat = wall->xrepeat << 3;
    midpoint = xb1[scan] - halfxdimen;
    numerator_step = -(ry1[scan] >> 2);
    denominator_step = (ry2[scan] - ry1[scan]) >> 8;
    numerator = mulscale5(rx1[scan], xdimen) + mulscale2(numerator_step, midpoint);
    denominator = mulscale11(rx1[scan] - rx2[scan], xdimen) + mulscale2(denominator_step, midpoint);
    base_scale = mulscale19(ry1[scan], xdimscale);
    scale_step = mulscale16(ry2[scan] - ry1[scan], xdimscale);

    /* As in ENGINE.C, interpolation needs a valid first sample and
     * pair. A zero divisor skips the corresponding endpoint write. */
    x = xb1[scan];
    if (denominator != 0) {
        texture = divscale12(numerator, denominator);
        swall[x] = mulscale21(texture, scale_step) + base_scale;
        texture *= repeat;
        lwall[x] = texture >> 18;
    }
    while (x + 4 <= xb2[scan]) {
        numerator += numerator_step;
        denominator += denominator_step;
        if (denominator != 0) {
            previous = texture;
            texture = divscale12(numerator, denominator);
            swall[x + 4] = mulscale21(texture, scale_step) + base_scale;
            texture *= repeat;
            lwall[x + 4] = texture >> 18;
        }
        midpoint = (previous + texture) >> 1;
        lwall[x + 2] = midpoint >> 18;
        lwall[x + 1] = (previous + midpoint) >> 19;
        lwall[x + 3] = (texture + midpoint) >> 19;
        swall[x + 2] = (swall[x] + swall[x + 4]) >> 1;
        swall[x + 1] = (swall[x] + swall[x + 2]) >> 1;
        swall[x + 3] = (swall[x + 4] + swall[x + 2]) >> 1;
        x += 4;
    }

    /* Finish the partial group with half and quarter steps. */
    if (x + 2 <= xb2[scan]) {
        numerator += numerator_step >> 1;
        denominator += denominator_step >> 1;
        if (denominator != 0) {
            previous = texture;
            texture = divscale12(numerator, denominator);
            swall[x + 2] = mulscale21(texture, scale_step) + base_scale;
            texture *= repeat;
            lwall[x + 2] = texture >> 18;
        }
        lwall[x + 1] = (texture + previous) >> 19;
        swall[x + 1] = (swall[x] + swall[x + 2]) >> 1;
        x += 2;
    }
    if (x + 1 <= xb2[scan]) {
        denominator += denominator_step >> 2;
        if (denominator != 0) {
            texture = divscale12(numerator + (numerator_step >> 2), denominator);
            swall[x + 1] = mulscale21(texture, scale_step) + base_scale;
            lwall[x + 1] = mulscale18(texture, repeat);
        }
    }

    if (lwall[xb1[scan]] < 0)
        lwall[xb1[scan]] = 0;
    if (lwall[xb2[scan]] >= repeat && repeat)
        lwall[xb2[scan]] = repeat - 1;
    if ((long)(short)(wall->cstat & 8) == 0)
        wallfront_return();

    repeat--;
    for (x = xb1[scan]; x <= xb2[scan]; x++)
        lwall[x] = repeat - lwall[x];
    wallfront_return();
}
