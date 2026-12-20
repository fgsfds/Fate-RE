// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Mirror completion. See docs/BUILD-SOURCE-REFERENCES.md for sources and ABI. */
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

#pragma pack(4)

extern sectortype sector[];
extern unsigned char chainstat, pow2char[], tempbuf[];
extern long chainplace, frameplace, ylookup[], transarea;
extern long window_left, window_top, window_right, window_bottom;
extern long mirror_row, mirror_z;
extern short mirror_sector;

#pragma aux koutp =\
	"out dx, al",\
	parm [edx][eax]\
	modify exact \

#define min(a, b) ((a)<(b)?(a):(b))
#pragma aux copybufbyte =\
	"test cl, 1",\
	"jz skip1",\
	"movsb",\
	"skip1: shr ecx, 2",\
	"jnc skip2",\
	"movsw",\
	"skip2: rep movsd",\
	parm [esi][edi][ecx]\

#pragma aux copybufreverse =\
	"shr ecx, 1",\
	"jnc skipit1",\
	"mov al, byte ptr [esi]",\
	"dec esi",\
	"mov byte ptr [edi], al",\
	"inc edi",\
	"skipit1: shr ecx, 1",\
	"jnc skipit2",\
	"mov ax, word ptr [esi-1]",\
	"sub esi, 2",\
	"ror ax, 8",\
	"mov word ptr [edi], ax",\
	"add edi, 2",\
	"skipit2: test ecx, ecx",\
	"jz endloop",\
	"begloop: mov eax, dword ptr [esi-3]",\
	"sub esi, 4",\
	"bswap eax",\
	"mov dword ptr [edi], eax",\
	"add edi, 4",\
	"dec ecx",\
	"jnz begloop",\
	"endloop:",\
	parm [esi][edi][ecx]\

extern void faketimerhandler(void);
extern void completemirror_restore(void);
#pragma aux completemirror_restore aborts modify exact [];

void completemirror(void)
{
	long j, k, l, x1, y1, x2, y2, dy, templong;
	char *ptr;

	/* Keep byte samples promoted to long for both Watcom releases. */

	if (chainstat)
	{
		/* Find the visible area between the two runs of horizon markers. */
		koutp(0x3ce, 4); koutp(0x3c4, 2);
		x1 = window_left; x2 = window_right;
		if ((mirror_z > sector[mirror_sector].ceilingz) && (mirror_z < sector[mirror_sector].floorz))
		{
			while (x2 >= x1)
			{
				koutp(0x3cf, x1&3);
				ptr = (char *)chainplace+ylookup[mirror_row]+(x1>>2);
				if ((long)ptr[0] != 255) break;
				x1++;
			}
			while (x2 >= x1)
			{
				koutp(0x3cf, x2&3);
				ptr = (char *)chainplace+ylookup[mirror_row]+(x2>>2);
				if ((long)ptr[0] != 255) break;
				x2--;
			}
			if (x1 > window_left) x1--;
			if (x2 < window_right) x2++;
		}

		if (x2 >= x1)
		{
			transarea += (x2-x1)*(window_bottom-window_top);

			for (dy=window_top;dy<=window_bottom;dy++)
			{
				k = 0;
				for (l=min(x2-x1, 3);l>=0;l--)
				{
					j = ((x2+1-(x1+l)+3)>>2);
					templong = x1+l;
					koutp(0x3cf, templong&3);
					ptr = (char *)chainplace+ylookup[dy]+(templong>>2);
					copybufbyte(ptr, &tempbuf[k], j);
					k += j;
				}
				k = 0;
				for (l=min(x2-x1, 3);l>=0;l--)
				{
					j = ((x2+1-(x1+l)+3)>>2);
					templong = window_left+window_right-(x1+l)-((j-1)<<2);
					koutp(0x3c5, pow2char[templong&3]);
					ptr = (char *)chainplace+ylookup[dy]+(templong>>2);
					copybufreverse(&tempbuf[k+j-1], ptr, j);
					k += j;
				}
				faketimerhandler();
			}
		}
	}
	else
	{
		/* Find the visible area between the two runs of horizon markers. */
		x1 = 0; x2 = window_right-window_left;
		if ((mirror_z > sector[mirror_sector].ceilingz) && (mirror_z < sector[mirror_sector].floorz))
		{
			ptr = (char *)frameplace+ylookup[mirror_row]+window_left;
			while (((long)ptr[x1] == 255) && (x2 >= x1)) x1++;
			while (((long)ptr[x2] == 255) && (x2 >= x1)) x2--;
			if (x1 > 0) x1--;
			if (x2 < window_right-window_left) x2++;
			x2 |= 3;
			if (x2 > window_right-window_left) x2 = window_right-window_left;
		}

		if (x2 >= x1)
		{
			transarea += (x2-x1)*(window_bottom-window_top);

			ptr = (char *)frameplace+ylookup[window_top]+window_left;
			y1 = window_right-window_left-x2; x2 -= x1; y2 = x2+1;
			for (dy=window_bottom-window_top;dy>=0;dy--)
			{
				copybufbyte(&ptr[x1+1], &tempbuf[0], y2);
				tempbuf[x2] = tempbuf[x2-1];
				copybufreverse(&tempbuf[x2], &ptr[y1], y2);
				ptr += ylookup[1];
				faketimerhandler();
			}
		}
	}
	completemirror_restore();
}
