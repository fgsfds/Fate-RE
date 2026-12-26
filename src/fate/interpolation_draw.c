// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
extern long numinterpolations, smoothratio;
extern long *curipos[];
extern long oldipos[], bakipos[];

long mulscale16(long, long);
#pragma aux mulscale16 =\
    "imul ebx",\
    "shrd eax, edx, 16",\
    parm nomemory [eax][ebx]\
    modify exact [eax edx]

/* The live delta wraps at 32 bits before the signed fixed-point multiply.
 * Applying the scaled adjustment can wrap again at the other endpoint. */
void dointerpolations(void)
{
    long i, delta = 0, previous_delta, scaled = 0;

    for (i = numinterpolations - 1; i >= 0; --i) {
        bakipos[i] = *curipos[i];
        previous_delta = delta;
        delta = (long)((unsigned long)*curipos[i] - (unsigned long)oldipos[i]);
        if (previous_delta != delta)
            scaled = mulscale16(delta, smoothratio);
        *curipos[i] = (long)((unsigned long)oldipos[i] + (unsigned long)scaled);
    }
}

void restoreinterpolations(void)
{
    long i;

    for (i = numinterpolations - 1; i >= 0; --i)
        *curipos[i] = bakipos[i];
}
