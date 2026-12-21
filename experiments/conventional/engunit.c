/* Ordered subset of the original engine. WCC386 can share returns
 * across these public functions without any external exit helpers. */
#define FATE_ENGINE_UNIT
#include "walfrnt.c"
#include "planes.c"
#undef min
#undef max
#include "transcol.c"
#undef min
#undef max
#include "loadart.c"
#include "clipline.c"
#include "scrncap.c"
#include "tilecopy.c"
#include "maskdraw.c"
#undef min
#undef max
#include "ceilspr.c"
#include "pushmove.c"
#include "rotpoint.c"
#include "palinit.c"
#include "setbrigh.c"
#undef min
#undef max
#include "fillpoly.c"
