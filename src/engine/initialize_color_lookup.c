// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Nearest palette initialization and search. See docs/BUILD-SOURCE-REFERENCES.md. */
extern char pow2char[];
extern unsigned char palette[768], coldist[8], colhere[125], colhead[1000];
extern long colnext[], colscan[], rdist[], gdist[], bdist[];
#define FASTPALGRIDSIZ 8

#ifndef FATE_ENGINE_UNIT
extern void finish_palette_lookup(void);
#pragma aux finish_palette_lookup aborts modify exact [];
#endif

#ifndef FATE_RENDER_UNIT
/* Both clears follow PRAGMAS.H clearbufbyte. The branch and count
   calculations are C. The string stores and the two alignment tests keep
   EAX at zero and advance EDI. Read EDI again after each possible store. */
extern unsigned long palette_clear_count(void);
#pragma aux palette_clear_count = value [ecx] modify exact [];
extern unsigned long palette_clear_address(void);
#pragma aux palette_clear_address = value [edi] modify exact [];
extern unsigned long palette_clear_tail(void);
#pragma aux palette_clear_tail = value [ebx] modify exact [];
extern void keep_palette_clear_tail(unsigned long);
#pragma aux keep_palette_clear_tail = "" parm [ebx] modify exact [];
extern unsigned long palette_clear_value(void);
#pragma aux palette_clear_value = value [eax] modify exact [];
extern void palette_store_byte(unsigned long value, unsigned long address);
#pragma aux palette_store_byte = "stosb" parm [eax] [edi] modify exact [edi];
extern void palette_store_word(unsigned long value, unsigned long address);
#pragma aux palette_store_word = "stosw" parm [eax] [edi] modify exact [edi];
extern void palette_store_words(unsigned long value, unsigned long address, unsigned long count);
#pragma aux palette_store_words = 0xf3 "stosw" parm [eax] [edi] [ecx] modify exact [ecx edi];
extern void palette_store_dwords(unsigned long value, unsigned long address, unsigned long count);
#pragma aux palette_store_dwords = "rep stosd" parm [eax] [edi] [ecx] modify exact [ecx edi];

/* Watcom copies EDI into EAX for a C byte test, losing the fill value. */
extern void align_palette_to_word(unsigned long value, unsigned long address, unsigned long count);
#pragma aux align_palette_to_word = "test edi,1" "jz aligned" "stosb" "dec ecx" "aligned:" \
    parm [eax] [edi] [ecx] modify exact [ecx edi];
extern void align_palette_to_dword(unsigned long value, unsigned long address, unsigned long count);
#pragma aux align_palette_to_dword = "test edi,2" "jz aligned" "stosw" "sub ecx,2" "aligned:" \
    parm [eax] [edi] [ecx] modify exact [ecx edi];

#define CLEAR_PALETTE_MEMORY(prefix) do { \
    unsigned long clear_address = palette_clear_address(); \
    if (palette_clear_count() >= 4UL) goto prefix##_bulk; \
    if (!((unsigned char)palette_clear_count() & 1)) goto prefix##_small_words; \
    palette_store_byte(palette_clear_value(), clear_address); \
    prefix##_small_words: \
    palette_store_words(palette_clear_value(), palette_clear_address(), palette_clear_count() >> 1); \
    goto prefix##_done; \
    prefix##_bulk: \
    align_palette_to_word(palette_clear_value(), clear_address, palette_clear_count()); \
    align_palette_to_dword(palette_clear_value(), palette_clear_address(), palette_clear_count()); \
    keep_palette_clear_tail(palette_clear_count()); \
    palette_store_dwords(palette_clear_value(), palette_clear_address(), palette_clear_count() >> 2); \
    if (!((unsigned char)palette_clear_tail() & 2)) goto prefix##_last_byte; \
    palette_store_word(palette_clear_value(), palette_clear_address()); \
    prefix##_last_byte: \
    if (!((unsigned char)palette_clear_tail() & 1)) goto prefix##_done; \
    palette_store_byte(palette_clear_value(), palette_clear_address()); \
    prefix##_done:; \
} while (0)

extern void prepare_clear(unsigned long, unsigned long, unsigned long);
#pragma aux prepare_clear = "" parm [edi][ecx][eax] modify exact [];

/* Register constraints only. Watcom loads the components unsigned and
   forms the bucket number with one LEA, including its padded origin. */
extern long green_scale(long);
#pragma aux green_scale = "" parm [esi] value [esi] modify exact [];
extern long component(long);
#pragma aux component = "" parm [ebx] value [ebx] modify exact [];
extern long bucket_bits(long);
#pragma aux bucket_bits = "" parm [ecx] value [ecx] modify exact [];
extern long bucket_bit(long);
#pragma aux bucket_bit = "" parm [esi] value [esi] modify exact [];

#endif

#define ROW FASTPALGRIDSIZ
#define PLANE (ROW * ROW)
#define ORIGIN (PLANE + ROW + 1)

void initialize_color_lookup(int rscale, int gscale, int bscale)
{
    long i, j, x, y, z;
    unsigned long cursor;

    /* Successive odd increments generate (64 - i) squared. */
#ifndef FATE_RENDER_UNIT
    gscale = green_scale(gscale);
#endif
    j = 0;
    for (i = 64; i >= 0; --i) {
        rdist[i] = rdist[128 - i] = (unsigned long)j * rscale;
        gdist[i] = gdist[128 - i] = (unsigned long)j * gscale;
        bdist[i] = bdist[128 - i] = (unsigned long)j * bscale;
        j += 129 - (i << 1);
    }

#ifdef FATE_RENDER_UNIT
    /* Watcom 10.0a expands the original Build byte-fill helper here.
     * The 10.5 comparison uses the C loops with shorter inline stores. */
    clearbufbyte((long)colhere, sizeof(colhere), 0);
    clearbufbyte((long)colhead, sizeof(colhead), 0);
    i = 255;
#else
    prepare_clear((unsigned long)colhere, sizeof(colhere), 0);
    CLEAR_PALETTE_MEMORY(bitset);
    i = 255;
    prepare_clear((unsigned long)colhead, sizeof(colhead), 0);
    CLEAR_PALETTE_MEMORY(heads);
#endif

    /* Link colors from high to low in an 8 by 8 by 8 grid. The final
       decrement of the integer cursor never forms a pointer before palette. */
    cursor = (unsigned long)&palette[768 - 3];
    for (; i >= 0; i--, cursor -= 3) {
#ifdef FATE_RENDER_UNIT
        const unsigned char *rgb = (const unsigned char *)cursor;
        j = (rgb[0] >> 3) * PLANE + (rgb[1] >> 3) * ROW + (rgb[2] >> 3) + ORIGIN;
        if (colhere[j >> 3] & pow2char[j & 7])
#else
        j = (component(((const unsigned char *)cursor)[1]) >> 3) * ROW
          + (component(((const unsigned char *)cursor)[0]) >> 3) * PLANE
          + (((const unsigned char *)cursor)[2] >> 3) + ORIGIN;
        if (bucket_bits(colhere[j >> 3]) & bucket_bit(pow2char[j & 7]))
#endif
            colnext[i] = colhead[j];
        else
            colnext[i] = -1;
        colhead[j] = i;
        colhere[j >> 3] |= pow2char[j & 7];
    }

    /* The search consumes this array backwards. Visit the center first. */
    i = 0;
    for (x = -PLANE; x <= PLANE; x += PLANE)
        for (y = -ROW; y <= ROW; y += ROW)
            for (z = -1; z <= 1; ++z)
                colscan[i++] = x + y + z;
    i = colscan[13];
    colscan[13] = colscan[26];
    colscan[26] = i;
#ifndef FATE_ENGINE_UNIT
    finish_palette_lookup();
#endif
}

#define min(a,b) ((a)<(b)?(a):(b))

#ifdef FATE_ENGINE_UNIT
#define finish_color_search(index) (index)
#else
/* Return through the shared stack cleanup with the winning index in EAX. */
extern long finish_color_search(long);
#pragma aux finish_color_search aborts parm [eax] modify exact [eax];
#endif

long getclosestcol(long r, long g, long b)
{
	long i, j, k, dist, mindist, retcol;
	char *pal1;

	j = (r>>3)*FASTPALGRIDSIZ*FASTPALGRIDSIZ+(g>>3)*FASTPALGRIDSIZ+(b>>3)+FASTPALGRIDSIZ*FASTPALGRIDSIZ+FASTPALGRIDSIZ+1;
	mindist = min(rdist[coldist[r&7]+64+8],gdist[coldist[g&7]+64+8]);
	mindist = min(mindist,bdist[coldist[b&7]+64+8]);
	mindist++;

	r = 64-r; g = 64-g; b = 64-b;

	retcol = -1;
	for(k=26;k>=0;k--)
	{
		i = colscan[k]+j;
		if ((colhere[i>>3] & pow2char[i&7]) == 0) continue;
		i = colhead[i];
		do
		{
			pal1 = (char *)&palette[i*3];
			dist = gdist[pal1[1]+g];
			if (dist < mindist)
			{
				dist += rdist[pal1[0]+r];
				if (dist < mindist)
				{
					dist += bdist[pal1[2]+b];
					if (dist < mindist) { mindist = dist; retcol = i; }
				}
			}
			i = colnext[i];
		} while (i >= 0);
	}
	/* Use the fast result when available. Otherwise scan in reverse index order. */
	i = retcol;
	if (i >= 0) return finish_color_search(i);

	mindist = 0x7fffffff;
	pal1 = (char *)&palette[768-3];
	for(i=255;i>=0;i--,pal1-=3)
	{
		dist = gdist[pal1[1]+g]; if (dist >= mindist) continue;
		dist += rdist[pal1[0]+r]; if (dist >= mindist) continue;
		dist += bdist[pal1[2]+b]; if (dist >= mindist) continue;
		mindist = dist; retcol = i;
	}
	return finish_color_search(retcol);
}
