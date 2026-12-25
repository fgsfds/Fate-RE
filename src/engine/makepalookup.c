// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Plain and tinted remaps. See docs/BUILD-SOURCE-REFERENCES.md. */
extern short numpalookups;
extern char *palookup[], permanentlock, paletteloaded;
#ifdef FATE_ENGINE_UNIT
extern unsigned char palette[768];
#else
extern char palette[];
#endif
#ifndef FATE_ENGINE_UNIT
extern long kmalloc(long);
extern void allocache(void *, long, void *);
#endif
extern long getclosestcol(long, long, long);
#define NULL ((void *)0)

#ifndef FATE_ENGINE_UNIT
#pragma aux mulscale16 =\
	"imul ebx",\
	"shrd eax, edx, 16",\
	parm nomemory [eax][ebx]\
	modify exact [eax edx]\

#endif

/* Keep the default promotion of the short count. The sprite renderer
 * has a separate prototype with a long divisor. */
#pragma aux palette_divscale16 =\
	"mov edx, eax",\
	"sar edx, 16",\
	"shl eax, 16",\
	"idiv ebx",\
	parm nomemory [eax][ebx]\
	modify exact [eax edx]\

#ifndef FATE_ENGINE_UNIT
extern void finish_palookup(void);
#pragma aux finish_palookup aborts modify exact [];
/* The common RET 8 pops the saved registers after this local frame adjustment. */
extern void release_palette_frame(void);
#pragma aux release_palette_frame = "add esp,24" modify exact [];
#endif

#define FP_OFF(x) ((long)(x))

void makepalookup(long palnum, char *remapbuf, signed char r, signed char g, signed char b, char dastat)
{
	long i, j, palscale;
	char *ptr, *ptr2;

	if (paletteloaded == 0) goto done;

	if (palookup[palnum] == NULL)
	{
		if ((palookup[palnum] = (char *)kmalloc(numpalookups<<8)) == NULL)
			allocache((long *)&palookup[palnum],numpalookups<<8,(unsigned char *)&permanentlock);
	}

	if (dastat == 0) goto done;
	if ((r|g|b|63) != 63) goto done;

	if ((r|g|b) == 0)
	{
		for(i=0;i<256;i++)
		{
			ptr = (char *)(FP_OFF(palookup[0])+remapbuf[i]);
			ptr2 = (char *)(FP_OFF(palookup[palnum])+i);
			for(j=0;j<numpalookups;j++)
				{ *ptr2 = *ptr; ptr += 256; ptr2 += 256; }
		}
	}
	else
	{
		ptr2 = (char *)FP_OFF(palookup[palnum]);
		for(i=0;i<numpalookups;i++)
		{
			palscale = palette_divscale16(i,numpalookups);
			for(j=0;j<256;j++)
			{
				ptr = (char *)&palette[remapbuf[j]*3];
				*ptr2++ = getclosestcol((long)ptr[0]+mulscale16(r-ptr[0],palscale),
												(long)ptr[1]+mulscale16(g-ptr[1],palscale),
												(long)ptr[2]+mulscale16(b-ptr[2],palscale));
			}
		}
	}

done:
#ifdef FATE_ENGINE_UNIT
    return;
#else
	release_palette_frame();
	finish_palookup();
#endif
}

#undef FP_OFF
