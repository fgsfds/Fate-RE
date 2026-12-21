/* Link-only slope driver. Provide storage and four unlinked engine hooks. */
#include "bgeom.h"

long asm1, asm3, chainplace, cosglobalang, singlobalang, globalhoriz;
long frameplace, viewoffset, globalposx, globalposy, globalposz;
long globalorientation, globalpal, globalshade, globalvisibility;
long globalx, globalx1, globalx2, globalx3, globaly, globaly1, globaly2, globaly3;
long globalz, globalzd, globalzx, globvis, halfxdimen, picanm[4096], totalclocklock;
long fpuasm, reciptable[2048], slopalookup[2048], waloff[4096], xdimenrecip, xdimenscale;
long xdimscale, ydimen, ylookup[1201];
char *palookup[256], chainstat, gotpic[512], pow2char[8];
unsigned char picsiz[4096], walock[4096];
short globalpicnum, tilesizx[4096], tilesizy[4096], numpalookups;
short umost[1600], dmost[1600], uplc[1600], dplc[1600];
unsigned short sqrtable[2048];
sectortype sector[1024];
walltype wall[8192];

extern void grouscan(long, long, short, char);
void faketimerhandler(void) {}
void loadtile(short tile) {}
#pragma aux setupslopevlin parm [eax][ebx][ecx] modify [edx];
void setupslopevlin(long sizes, long texture, long stride) {}
#pragma aux slopevlin parm [eax][ebx][ecx][edx][esi][edi];
void slopevlin(long dest, long depth, long shades, long count, long u, long v) {}

int main(void)
{
    /* An empty ceiling is culled before any drawing. */
    grouscan(0, 0, 0, 0);
    return 0;
}
