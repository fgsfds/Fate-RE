/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
#include "bgeom.h"
#include "bsprite.h"

extern long map_version;
extern short numsectors, numwalls;
extern unsigned char show_2d_sectors[128], show_2d_walls[1024], sprite_visibility[512];

extern int read_mode_in_edx(int);
#pragma aux read_mode_in_edx = parm [edx] value [edx] modify exact [];
extern void z_stays_in_ecx(long *);
#pragma aux z_stays_in_ecx = "" parm [ecx] modify exact [];
extern int kopen4load(const char *, int);
#pragma aux kopen4load parm [eax] [edx] modify exact [eax ebx ecx edx];
extern long kread(int, void *, long);
#pragma aux kread parm [eax] [edx] [ebx] modify exact [eax ebx];
extern void kclose(int);
#pragma aux kclose parm [eax] modify exact [eax];
extern void initspritelists(void);
#ifdef FATE_RENDER_UNIT
/* These two functions are defined later in the same Build unit. */
extern int insertsprite(short, short);
#else
#pragma aux initspritelists modify exact [eax];
extern int insertsprite(int, int);
#pragma aux insertsprite parm [eax] [edx] modify exact [eax];
#endif
extern void updatesector(long, long, short *);
#ifndef FATE_RENDER_UNIT
#pragma aux updatesector parm [eax] [edx] [ebx] modify exact [eax];
#endif

/* Build clearbuf preserves EAX, so all three maps share one zero. */
extern void clear_map(void *, unsigned, unsigned);
#pragma aux clear_map = "rep stosd" parm [edi] [ecx] [eax] modify exact [edi ecx];

#ifndef FATE_WALL_UNIT
extern void release_load_map(void);
#pragma aux release_load_map = "add esp,16" modify exact [];
extern int finish_load_map(int);
#pragma aux finish_load_map aborts parm [eax] modify exact [eax];
#endif

extern int load_result_in_eax(int);
#pragma aux load_result_in_eax = parm [eax] value [eax] modify exact [];
/* The first read width can be prepared between the map clears. */
extern int size_in_ebx(int);
#pragma aux size_in_ebx = parm [ebx] value [ebx] modify exact [];
extern int load_build_map(const char *, long *, long *, long *, short *, short *);
#ifndef FATE_RENDER_UNIT
#pragma aux load_build_map parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
#endif

int load_build_map(const char *name, long *x, long *y, long *z, short *angle, short *start_sector)
{
    int result, raw_fd;
    short fd;
    struct {
        long *saved_z;
        int saved_fd;
        short sprite_count;
        short pad;
    } frame;
    short index;

    frame.saved_z = z;
    z_stays_in_ecx(z);
    raw_fd = kopen4load(name, read_mode_in_edx(0));
    fd = (short)raw_fd;
    frame.saved_fd = raw_fd;
    if (fd == -1) {
        map_version = 7;
        result = load_result_in_eax(fd);
        goto done;
    }
    kread(fd, &map_version, sizeof map_version);
    if (map_version != 7) {
        result = load_result_in_eax(-1);
        goto done;
    }

    initspritelists();
    clear_map(show_2d_sectors, sizeof show_2d_sectors / sizeof(unsigned long), 0);
    clear_map(sprite_visibility, sizeof sprite_visibility / sizeof(unsigned long), 0);
    clear_map(show_2d_walls, sizeof show_2d_walls / sizeof(unsigned long), 0);
    kread(fd, x, size_in_ebx(sizeof *x));
    kread(fd, y, sizeof *y);
    kread(fd, frame.saved_z, sizeof *z);
    kread(fd, angle, sizeof *angle);
    kread(fd, start_sector, sizeof *start_sector);
    kread(fd, &numsectors, sizeof numsectors);
    kread(fd, sector, (unsigned)numsectors * sizeof *sector);
    kread(fd, &numwalls, sizeof numwalls);
    kread(fd, wall, (unsigned)numwalls * sizeof *wall);
    kread(fd, (void *)&frame.sprite_count, sizeof frame.sprite_count);
    kread(fd, sprite, (unsigned)frame.sprite_count * sizeof *sprite);
    for (index = 0; index < frame.sprite_count; ++index)
        insertsprite(sprite[index].sectnum, sprite[index].statnum);
    updatesector(*x, *y, start_sector);
    kclose((short)frame.saved_fd);
    result = load_result_in_eax(0);
done:
#ifdef FATE_WALL_UNIT
    return load_result_in_eax(result);
#else
    release_load_map();
    return finish_load_map(result);
#endif
}
