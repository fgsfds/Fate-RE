#ifndef FATE_MOVEMENT_H
#define FATE_MOVEMENT_H

#include "bsprite.h"

extern short tilesizy[];
long clipmove(long *x, long *y, long *z, short *sectnum,
              long xvect, long yvect, long walldist,
              long ceildist, long flordist, char cliptype);
int changespritesect(short spritenum, short newsectnum);
void getzrange(long x, long y, long z, short sectnum,
               long *ceilz, long *ceilhit, long *florz, long *florhit,
               long walldist, char cliptype);

#endif
