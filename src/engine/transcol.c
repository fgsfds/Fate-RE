// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release
#define max(a,b) ((a)>(b)?(a):(b))
#define min(a,b) ((a)<(b)?(a):(b))
#define FP_OFF(p) ((long)(p))
extern char chainstat;
extern char *palookup[];
extern short uwall[], dwall[], startumost[], startdmost[], tilesizx[], tilesizy[], globalpicnum;
extern long xdimen, windowx1, windowy1, globalpal, globvis, globalshade;
extern long globalyscale, globalzd, globalhoriz, globalxpanning;
extern long swall[], lwall[], waloff[], ylookup[], viewoffset, chainplace, frameplace, transarea;
extern long getpalookup(long,long);
extern long mulscale16(long,long);
extern long tvlineasm1(long,long,long,long,long,long);
#pragma aux tvlineasm1 parm [eax][ebx][ecx][edx][esi][edi];
#pragma aux mulscale16 =\
	"imul ebx",\
	"shrd eax, edx, 16",\
	parm nomemory [eax][ebx]\
	modify exact [eax edx];

void transmaskvline(long x)
{
	long vplc, vinc, p, i, palookupoffs, bufplc;
	short y1v, y2v;

	if ((x < 0) || (x >= xdimen)) return;

	y1v = max(uwall[x],startumost[x+windowx1]-windowy1);
	y2v = min(dwall[x],startdmost[x+windowx1]-windowy1);
	y2v--;
	if (y2v < y1v) return;

	palookupoffs = FP_OFF(palookup[globalpal]) +
		(getpalookup(mulscale16(swall[x],globvis),globalshade)<<8);

	vinc = (unsigned long)swall[x]*globalyscale;
	vplc = (unsigned long)globalzd + (unsigned long)vinc*(y1v-globalhoriz+1);

	i = lwall[x]+globalxpanning;
	if (i >= tilesizx[globalpicnum]) i %= tilesizx[globalpicnum];
	bufplc = waloff[globalpicnum]+i*tilesizy[globalpicnum];

	if (chainstat != 0)
		p = ylookup[y1v]+((x+viewoffset)>>2)+chainplace;
	else
		p = ylookup[y1v]+x+frameplace+viewoffset;

	tvlineasm1(
		vinc, palookupoffs,
		y2v-y1v, vplc,
		bufplc, p);

	transarea += y2v-y1v;
}

/* The pair shares the single-column epilogue above. Fixed-point
   positions and increments use the rasterizer's 32-bit wraparound. */
extern long raster_group_positions[4], raster_group_increments[4];
extern long raster_group_palettes[4], raster_group_texture_offsets[4];
/* The paired rasterizer takes the second step and end pointer in
   asm1/asm2, and returns the two updated texture positions there. */
extern long asm1, asm2;
extern short translucent_tile_shift;
extern void setuptvlineasm2(long, unsigned char *, unsigned char *);
#pragma aux setuptvlineasm2 parm [eax][ebx][ecx];
extern void tvlineasm2(long, long, long, long, long, long);
#pragma aux tvlineasm2 parm [eax][ebx][ecx][edx][esi][edi];
extern void faketimerhandler(void);

void transmaskvline2(long x)
{
	long i, y1, y2, x2;
	short y1ve[2], y2ve[2];

	if ((x < 0) || (x >= xdimen)) return;
	if (x == xdimen-1) { transmaskvline(x); return; }

	if (chainstat != 0)
		x2 = x + 4;      /* next column in the same VGA plane */
	else
		x2 = x + 1;

	y1ve[0] = max(uwall[x],startumost[x+windowx1]-windowy1);
	y2ve[0] = min(dwall[x],startdmost[x+windowx1]-windowy1)-1;
	if (y2ve[0] < y1ve[0]) { transmaskvline(x2); return; }
	y1ve[1] = max(uwall[x2],startumost[x2+windowx1]-windowy1);
	y2ve[1] = min(dwall[x2],startdmost[x2+windowx1]-windowy1)-1;
	if (y2ve[1] < y1ve[1]) { transmaskvline(x); return; }

	raster_group_palettes[0] = FP_OFF(palookup[globalpal]) +
		(getpalookup(mulscale16(swall[x],globvis),globalshade)<<8);
	raster_group_palettes[1] = FP_OFF(palookup[globalpal]) +
		(getpalookup(mulscale16(swall[x2],globvis),globalshade)<<8);

	setuptvlineasm2(translucent_tile_shift,
		(unsigned char *)raster_group_palettes[0],
		(unsigned char *)raster_group_palettes[1]);

	raster_group_increments[0] = (unsigned long)swall[x]*globalyscale;
	raster_group_increments[1] = (unsigned long)swall[x2]*globalyscale;
	raster_group_positions[0] = (unsigned long)globalzd +
		(unsigned long)raster_group_increments[0]*(y1ve[0]-globalhoriz+1);
	raster_group_positions[1] = (unsigned long)globalzd +
		(unsigned long)raster_group_increments[1]*(y1ve[1]-globalhoriz+1);

	i = lwall[x] + globalxpanning;
	if (i >= tilesizx[globalpicnum]) i %= tilesizx[globalpicnum];
	raster_group_texture_offsets[0] = waloff[globalpicnum]+i*tilesizy[globalpicnum];

	i = lwall[x2] + globalxpanning;
	if (i >= tilesizx[globalpicnum]) i %= tilesizx[globalpicnum];
	raster_group_texture_offsets[1] = waloff[globalpicnum]+i*tilesizy[globalpicnum];

	y1 = max(y1ve[0],y1ve[1]);
	y2 = min(y2ve[0],y2ve[1]);

	if (chainstat != 0)
		i = ((x+viewoffset)>>2)+chainplace;
	else
		i = x+frameplace+viewoffset;

	/* Draw the exposed top, then the shared band and the longer tail. */
	if (y1ve[0] != y1ve[1])
	{
		if (y1ve[0] < y1)
			raster_group_positions[0] = tvlineasm1(
				raster_group_increments[0], raster_group_palettes[0],
				y1-y1ve[0]-1, raster_group_positions[0],
				raster_group_texture_offsets[0], ylookup[y1ve[0]]+i);
		else
			raster_group_positions[1] = tvlineasm1(
				raster_group_increments[1], raster_group_palettes[1],
				y1-y1ve[1]-1, raster_group_positions[1],
				raster_group_texture_offsets[1], ylookup[y1ve[1]]+i+1);
	}

	if (y2 > y1)
	{
		asm1 = raster_group_increments[1];
		asm2 = ylookup[y2]+i+1;
		tvlineasm2(raster_group_positions[1], raster_group_increments[0],
			raster_group_texture_offsets[0], raster_group_texture_offsets[1],
			raster_group_positions[0], ylookup[y1]+i);
		transarea += ((y2-y1)<<1);
	}
	else
	{
		asm1 = raster_group_positions[0];
		asm2 = raster_group_positions[1];
	}

	if (y2ve[0] > y2ve[1])
		tvlineasm1(
			raster_group_increments[0], raster_group_palettes[0],
			y2ve[0]-y2-1, asm1,
			raster_group_texture_offsets[0], ylookup[y2+1]+i);
	else if (y2ve[0] < y2ve[1])
		tvlineasm1(
			raster_group_increments[1], raster_group_palettes[1],
			y2ve[1]-y2-1, asm2,
			raster_group_texture_offsets[1], ylookup[y2+1]+i+1);

	faketimerhandler();
}
