// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Mirror preparation. See docs/BUILD-SOURCE-REFERENCES.md for sources and ABI. */
#pragma pack(1)
typedef struct
{
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat;
    short ceilingpicnum, ceilingheinum;
    signed char ceilingshade;
    char ceilingpal, ceilingxpanning, ceilingypanning;
    short floorpicnum, floorheinum;
    signed char floorshade;
    char floorpal, floorxpanning, floorypanning;
    char visibility, filler;
    short lotag, hitag, extra;
} sectortype;

typedef struct
{
    long x, y;
    short point2, nextwall, nextsector, cstat;
    short picnum, overpicnum;
    signed char shade;
    char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} walltype;
#pragma pack(4)

extern walltype wall[];
extern sectortype sector[];
extern unsigned char chainstat, pow2char[];
extern long chainplace, frameplace, ylookup[];
extern long window_left, window_top, window_right, window_bottom;
extern long mirror_row, mirror_z;
extern short mirror_sector;

#pragma aux koutp =\
	"out dx, al",\
	parm [edx][eax]\
	modify exact \

#define min(a, b) ((a)<(b)?(a):(b))
#define max(a, b) ((a)>(b)?(a):(b))
#pragma aux scale =\
	"imul ebx",\
	"idiv ecx",\
	parm nomemory [eax][ebx][ecx]\
	modify exact [eax edx]\

#pragma aux clearbufbyte =\
	"cmp ecx, 4",\
	"jae longcopy",\
	"test cl, 1",\
	"jz preskip",\
	"stosb",\
	"preskip: shr ecx, 1",\
	"rep stosw",\
	"jmp endit",\
	"longcopy: test edi, 1",\
	"jz skip1",\
	"stosb",\
	"dec ecx",\
	"skip1: test edi, 2",\
	"jz skip2",\
	"stosw",\
	"sub ecx, 2",\
	"skip2: mov ebx, ecx",\
	"shr ecx, 2",\
	"rep stosd",\
	"test bl, 2",\
	"jz skip3",\
	"stosw",\
	"skip3: test bl, 1",\
	"jz endit",\
	"stosb",\
	"endit:",\
	parm [edi][ecx][eax]\
	modify [ebx]\

extern long getangle(long dx, long dy);

/* The shared return pops the saved registers after the local frame. */
extern void release_mirror_frame(void);
#pragma aux release_mirror_frame = "add esp, 28" modify exact [];
extern void preparemirror_restore(void);
#pragma aux preparemirror_restore aborts modify exact [];

void preparemirror(long dax, long day, long daz, short daang,
                   long dahoriz, short dawall, short dasector,
                   long *tposx, long *tposy, short *tang)
{
	long i, j, x, y, dx, dy;

	x = wall[dawall].x; dx = wall[wall[dawall].point2].x-x;
	y = wall[dawall].y; dy = wall[wall[dawall].point2].y-y;
	j = dx*dx + dy*dy; if (j == 0) goto done;
	i = (((dax-x)*dx + (day-y)*dy)<<1);
	*tposx = (x<<1) + scale(dx, i, j) - dax;
	*tposy = (y<<1) + scale(dy, i, j) - day;
	*tang = (((getangle(dx, dy)<<1)-daang)&2047);

	mirror_z = daz; mirror_sector = dasector;
	if ((daz > sector[dasector].ceilingz) && (daz < sector[dasector].floorz))
	{
		/* Mark the horizon so mirror completion can find the visible bounds. */
		mirror_row = scale(dahoriz-100, window_right-window_left, 320)+((window_top+window_bottom)>>1);
		if ((daz<<1) > sector[dasector].ceilingz+sector[dasector].floorz)
			mirror_row--; else mirror_row++;
		mirror_row = min(max(mirror_row, window_top), window_bottom);
		if (chainstat != 0)
		{
			koutp(0x3c4, 2);
			j = ylookup[mirror_row]+chainplace;
			x = min(window_left+4, window_right+1)-1;
			for (i=x;i>=window_left;i--)
			{
				koutp(0x3c5, pow2char[i&3]);
				clearbufbyte((i>>2)+j, (window_right+4-i)>>2, -1L);
			}
		}
		else
		{
			clearbufbyte(frameplace+ylookup[mirror_row]+window_left, window_right-window_left+1, -1L);
		}
	}

done:
	release_mirror_frame();
	preparemirror_restore();
}
