/* October engine paths in original relative order. Grouping lets WCC386
 * share the VESA, presentation, wall, column and ceiling return sequences.
 * All includes are staged directly from the engine sources. */
#define FATE_ENGINE_UNIT
#define FATE_WALL_UNIT
#define FATE_RENDER_UNIT

#include "vesabios.c"
#include "vesainit.c"
#include "vesapage.c"
#include "presregs.c"
#include "vesares.c"
#include "engheap.c"
#include "rooms.c"
#include "scanfull.c"
#include "walfrnt.c"
#include "sprfront.c"
#include "bfront.c"
#include "wallbnch.c"
#undef min
#undef max
#include "prepwall.c"
#include "planes.c"
#undef min
#undef max
#include "wcols.c"
#undef min
#undef max
#undef umost
#undef dmost
#include "transwal.c"
#include "loadpal.c"
#include "hline.c"
#include "transcol.c"
#undef min
#undef max

#include "page100.c"
#include "loadart.c"
#include "clipline.c"
#include "scrncap.c"
#include "tilecopy.c"
#include "drawproj.c"
#include "maskdraw.c"
#undef min
#undef max
#include "spr100.c"
#undef min
#undef max
#include "ceilspr.c"

#include "pushmove.c"
#include "rotpoint.c"
#include "text16.c"
#include "text256.c"
#undef FP_OFF
#include "palookmk.c"
#include "palinit.c"
#undef min
#include "stereo.c"
#include "setbrigh.c"
#include "clpoly.c"
#include "fillpoly.c"
#undef min
#undef max
#include "cmpmir.c"
