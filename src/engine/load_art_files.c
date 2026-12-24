// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Tile and ART handling. See docs/BUILD-SOURCE-REFERENCES.md. */
#define MAXTILES 4096

extern short tilesizx[], tilesizy[];
extern unsigned char art_tile_file[], walock[], debug_tile_loads;
extern long waloff[MAXTILES], art_tile_offsets[MAXTILES];
extern long loaded_art_number, art_file_position, shutdown_art_handle;
extern char art_filename[], tile_load_message[];
extern long picanm[], pow2long[];
extern unsigned char picsiz[];
extern long art_size, art_file_count, art_header_version, art_header_total_tiles;
extern long art_cache_bytes, art_tile_cache;
/* The original gotpic bitmap tracks visibility for 4,096 tiles. */
extern long art_tile_locks[];

#ifndef FATE_ENGINE_UNIT
extern void finish_tile_load(void);
#pragma aux finish_tile_load aborts modify exact [];
#endif
extern void shutdown_close_art(long handle);
#pragma aux shutdown_close_art parm [eax] modify exact [eax];
extern long open_tile_art(const char *file, long mode);
#pragma aux open_tile_art parm [eax] [edx] value [eax] modify exact [eax edx];
extern void seek_tile_art(long handle, long distance, long origin);
#pragma aux seek_tile_art parm [eax] [edx] [ebx] modify exact [eax edx ebx];
extern void read_tile_art(long handle, void *pixels, long bytes);
#pragma aux read_tile_art parm [eax] [edx] [ebx] modify exact [eax edx ebx];
extern void faketimerhandler(void);
#pragma aux faketimerhandler modify exact [eax];
extern void allocache(long *slot, long size, unsigned char *lock);
#pragma aux allocache parm [eax] [edx] [ebx] modify exact [eax edx ebx];
extern int printf(const char *, ...);
#pragma aux printf parm caller [] modify exact [eax];
extern char *strcpy(char *destination, const char *source);
#pragma aux strcpy parm [eax] [edx] modify exact [eax edx];
/* The engine heap is a public entry even when its implementation is compiled
 * here. A separate declaration keeps WCC386 from bypassing it for malloc. */
extern void *allocate_art_memory(unsigned size);
#pragma aux allocate_art_memory "engine_malloc_" parm [eax] value [eax] modify exact [eax];
extern void initcache(long address, long size);
#pragma aux initcache parm [eax] [edx] modify exact [eax edx];

extern void clearbuf(long address, long dwords, long value);
#pragma aux clearbuf = "rep stosd" parm [edi] [ecx] [eax] modify exact [edi ecx];

#ifndef FATE_ENGINE_UNIT
/* Like loadtile, the loader exits through the shared six-register return.
   Release its three local slots with the result in EAX. */
extern void release_art_frame(long result);
#pragma aux release_art_frame = "add esp,12" parm [eax] modify exact [];
#endif

void loadtile(short tile)
{
    char *pixels;
    long number, size, index;

    /* The signed low word is the tile argument. Keep its full-width
       extension for the upper bound, dimensions and archive lookup. */
    if (tile < 0 || (index = tile) >= MAXTILES)
        goto done;
    size = tilesizx[index] * tilesizy[index];
    if (size <= 0)
        goto done;

    number = art_tile_file[index];
    if (number != loaded_art_number) {
        if (shutdown_art_handle != -1)
            shutdown_close_art(shutdown_art_handle);
        loaded_art_number = number;
        art_file_position = 0L;

        art_filename[7] = (number % 10) + '0';
        art_filename[6] = ((number / 10) % 10) + '0';
        art_filename[5] = ((number / 100) % 10) + '0';
        shutdown_art_handle = open_tile_art(art_filename, 0);
        faketimerhandler();
    }

    if (debug_tile_loads)
        printf(tile_load_message, (long)tile);

    if (!waloff[tile]) {
        walock[tile] = 199;
        allocache(&waloff[tile], size, &walock[tile]);
    }

    if (art_file_position != art_tile_offsets[tile]) {
        seek_tile_art(shutdown_art_handle, (unsigned long)art_tile_offsets[tile] - art_file_position, 1);
        faketimerhandler();
    }
    pixels = (char *)waloff[tile];
    read_tile_art(shutdown_art_handle, pixels, size);
    faketimerhandler();
    art_file_position = (unsigned long)art_tile_offsets[tile] + size;
done:
#ifdef FATE_ENGINE_UNIT
    return;
#else
    finish_tile_load();
#endif
}

long allocatepermanenttile(short tile, long width, long height)
{
    long j, size;

    if (width <= 0 || height <= 0 || (tile & ~(MAXTILES - 1)) != 0)
        return 0;

    size = (unsigned long)width * height;
    walock[tile] = 255;
    allocache(&waloff[tile], size, &walock[tile]);
    tilesizx[tile] = width;
    tilesizy[tile] = height;
    picanm[tile] = 0;

    j = 15;
    while (j > 1 && pow2long[j] > width)
        j--;
    picsiz[tile] = (char)j;
    j = 15;
    while (j > 1 && pow2long[j] > height)
        j--;
    picsiz[tile] += (char)(j << 4);
    return waloff[tile];
}

long load_art_files(const char *filename)
{
    long offset, first, last, size;
    short handle, i, j, number;
    long result;

    strcpy(art_filename, filename);
    for (i = 0; (long)i < MAXTILES; i++) {
        tilesizx[i] = 0;
        tilesizy[i] = 0;
        picanm[i] = 0L;
    }

    art_size = 0L;
    art_file_count = 0;
    do {
        number = art_file_count;
        art_filename[7] = (number % 10) + '0';
        art_filename[6] = ((number / 10) % 10) + '0';
        art_filename[5] = ((number / 100) % 10) + '0';
        if ((handle = open_tile_art(art_filename, 0)) != -1) {
            read_tile_art(handle, &art_header_version, 4);
            if (art_header_version != 1) {
                result = -1;
                goto done;
            }
            read_tile_art(handle, &art_header_total_tiles, 4);
            read_tile_art(handle, &first, 4);
            read_tile_art(handle, &last, 4);
            read_tile_art(handle, &tilesizx[first], (last - first + 1) << 1);
            read_tile_art(handle, &tilesizy[first], (last - first + 1) << 1);
            read_tile_art(handle, &picanm[first], (last - first + 1) << 2);

            /* Four 32-bit fields, then eight metadata bytes per tile.
               Fate accumulates unpadded pixel lengths. */
            offset = 16 + ((last - first + 1) << 3);
            for (i = first; i <= last; i++) {
                art_tile_file[i] = number;
                art_tile_offsets[i] = offset;
                size = (long)(tilesizx[i] * tilesizy[i]);
                offset += (unsigned long)size;
                art_size += (unsigned long)size;
            }
            shutdown_close_art(handle);
            art_file_count++;
        }
    } while (number != art_file_count);

    clearbuf((long)art_tile_locks, (MAXTILES + 31) >> 5, 0L);

    /* Start with at least one MiB and retry in 64 KiB steps. */
    art_cache_bytes = art_size > 1048576 ? art_size : 1048576;
    while ((art_tile_cache = (long)allocate_art_memory(art_cache_bytes)) == 0L) {
        art_cache_bytes -= 65536L;
        if (art_cache_bytes < 65536) {
            result = -1;
            goto done;
        }
    }
    initcache(art_tile_cache, art_cache_bytes);

    /* Pack the width and height exponents into the low and high nibbles. */
    for (i = 0; (long)i < MAXTILES; i++) {
        j = 15;
        while ((long)j > 1 && pow2long[j] > tilesizx[i])
            j--;
        picsiz[i] = (char)j;
        j = 15;
        while ((long)j > 1 && pow2long[j] > tilesizy[i])
            j--;
        picsiz[i] += (char)(j << 4);
    }

    shutdown_art_handle = -1;
    loaded_art_number = -1;
    art_file_position = 0L;
    result = 0;
done:
#ifdef FATE_ENGINE_UNIT
    return result;
#else
    release_art_frame(result);
    finish_tile_load();
#endif
}
