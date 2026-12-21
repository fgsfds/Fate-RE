/* Link-only editor driver. This is test storage, with no game state. */
#include "bgeom.h"
#include "bsprite.h"

long qsetmode, pageoffset, ydim16, numframes, stereofps;
long wx1, wx2, wy1, wy2, chainplace, frameplace, ylookup[1201];
char chainstat, pow2char[8], *palookup[256];
short startumost[1600], startdmost[1600], sintable[2048];
short editstatus, pointhighlight, linehighlight, highlightcnt;
short numwalls, numsectors, headspritesect[1025], nextspritesect[4096];
char show2dsprite[512], show2dwall[1024];
walltype wall[8192];
spritetype sprite[4096];

extern void draw2dscreen(long, long, short, long, short);
void faketimerhandler(void) {}

int main(void)
{
    /* Request the editor member. Skip rendering without a video mode. */
    qsetmode = 200;
    draw2dscreen(0, 0, 0, 256, 0);
    return 0;
}
