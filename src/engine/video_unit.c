/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman.
 * See BUILDLIC.TXT. Put the two return owners first for Watcom 10.5.
 * The 10.0a conventional renderer can use the original procedure order. */
#define FATE_ENGINE_UNIT

#include "ceilspr.c"
#include "transcol.c"
#undef min
#undef max

#include "vesainit.c"
#include "vesapage.c"
#include "presregs.c"
#include "walfrnt.c"
#include "transwal.c"
#include "loadart.c"
#include "scrncap.c"
#include "maskdraw.c"
#undef min
#undef max
#include "fillpoly.c"

/* Uses mulscale16 and the final five pops in transmaskvline. */
#include "viewang.c"
