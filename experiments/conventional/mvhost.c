/* Link-only movement state. WLINK assigns all storage and relocations.
 * The entry call asks for zero displacement and reads no map data. */
#include "bgeom.h"
#include "bsprite.h"

sectortype sector[1024];
walltype wall[8192];
spritetype sprite[4096];
short numsectors, editstatus, headspritesect[1025], nextspritesect[4096];
short tilesizx[4096], tilesizy[4096], sintable[2048];
long picanm[4096];
unsigned short sqrtable[2048];
short clipnum, clipsectnum, clipsectorlist[1024], clipobjectval[1024], hitwalls[4];
long clipx1[1024], clipx2[1024], clipy1[1024], clipy2[1024], rxi[8], ryi[8];

long waloff[4096];
short radarang[1280];
unsigned char chainstat, pow2char[8];
long chainplace, frameplace, ylookup[2048];
long window_left, window_top, window_right, window_bottom;
long mirror_row, mirror_z;
short mirror_sector;

/* Only the renderer trial links the asset loader. */
void loadtile(short tile) {}

extern long clipmove(long *x, long *y, long *z, short *sectnum,
                     long xvect, long yvect, long walldist,
                     long ceildist, long flordist, char cliptype);

int main(void)
{
    long x = 0, y = 0, z = 0;
    short index = -1;
    return clipmove(&x, &y, &z, &index, 0, 0, 0, 0, 0, 0);
}
