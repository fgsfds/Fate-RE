// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release
/* Adapted from gamesrc-ver-recreation/build, ENGINE.C:4652-4679,
 * revision 88ffca1bdb8d93c731f6d02e62ae5119393bc73b, before 19960427. */
extern unsigned short sqrtable[];
#ifndef FATE_RENDER_UNIT
extern void finish_sqrt_table(void);
#pragma aux finish_sqrt_table "shared_graphics_epilogue_" aborts modify exact [eax];
#endif

extern long abs_sqrt_error(long);
#pragma aux abs_sqrt_error = "test eax,eax" "jns positive" "neg eax" "positive:" parm nomemory [eax];

void initksqrt(void)
{
    unsigned long index, root, radicand;
    /* Watcom keeps the prior estimate and the squared error in one register. */
    long prior_or_error;

    for (index = 0; index < 2048; ++index) {
        root = 128;
        radicand = index << 20;
        /* Stop when consecutive integer Newton estimates differ by at most one. */
        do {
            prior_or_error = root;
            root = (root + radicand / root) >> 1;
        } while (prior_or_error - root + 1 > 2);

        /* Compare neighboring squares using (root +/- 1)^2 - root^2. */
        prior_or_error = root * root - radicand;
        while (abs_sqrt_error(prior_or_error - 2 * root + 1) < abs_sqrt_error(prior_or_error)) {
            prior_or_error += -(2 * root) + 1;
            --root;
        }
        while (abs_sqrt_error(prior_or_error + 2 * root + 1) < abs_sqrt_error(prior_or_error)) {
            prior_or_error += 2 * root + 1;
            ++root;
        }
        sqrtable[index] = (unsigned short)root;
    }
#ifndef FATE_RENDER_UNIT
    finish_sqrt_table();
#endif
}
