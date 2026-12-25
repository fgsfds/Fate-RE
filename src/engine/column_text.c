/* The common RET 8 is emitted at the end of wallscan. */
#define FATE_ENGINE_UNIT
#define FATE_WALL_UNIT
#include "wallcols.c"
#undef min
#undef max
#undef FP_OFF
#include "scrntxt.c"

extern long kmalloc(long);
extern void allocache(void *, long, void *);
#include "palookmk.c"

/* The two map functions share the same RET 8 as text and palette setup. */
#include "loadmap.c"
#include "savemap.c"
#include "egatext.c"
