/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
typedef struct { unsigned char bytes[40]; } MapSector;
typedef struct { unsigned char bytes[32]; } MapWall;
typedef struct { unsigned char bytes[44]; } MapSprite;

enum { MAP_OPEN_FLAGS = 0x261, MAP_WRITE_MODE = 0x80 };
#define MAX_STATUS 1024
extern long map_version;
extern short numsectors, numwalls, headspritestat[], nextspritestat[];
extern MapSector sector[];
extern MapWall wall[];
extern MapSprite sprite[];
extern int open(const char *, int, ...);
#pragma aux open parm caller [] modify exact [eax ebx ecx edx];
extern int write(int, const void *, unsigned);
#pragma aux write parm [eax] [edx] [ebx] modify exact [eax ebx];
extern int close(int);
#pragma aux close parm [eax] modify exact [eax];

/* The shared wallscan epilogue restores EBP, EDI and ESI and pops
 * the last two parameters. Release just this function's local slots. */
extern void release_map_save_frame(void);
#pragma aux release_map_save_frame = "add esp,8" modify exact [];
extern void finish_save_map(int);
#pragma aux finish_save_map aborts parm [eax] modify exact [eax];

int save_build_map(const char *name, const long *x, const long *y, const long *z,
                   const short *angle, const short *start_sector)
{
    short fd, index, status, count;
    int result;

    if ((fd = open(name, MAP_OPEN_FLAGS, MAP_WRITE_MODE)) == -1) {
        result = -1;
        goto done;
    }

    write(fd, &map_version, sizeof map_version);
    write(fd, x, sizeof *x);
    write(fd, y, sizeof *y);
    write(fd, z, sizeof *z);
    write(fd, angle, sizeof *angle);
    write(fd, start_sector, sizeof *start_sector);
    write(fd, &numsectors, sizeof numsectors);
    write(fd, sector, sizeof *sector * numsectors);
    write(fd, &numwalls, sizeof numwalls);
    write(fd, wall, sizeof *wall * numwalls);

    /* Count and write sprites in the engine's status-list order.
     * Status 1024 is the free list and never goes into the file. */
    count = 0;
    for (status = 0; (long)status < MAX_STATUS; ++status) {
        index = headspritestat[status];
        while (index != -1) {
            ++count;
            index = nextspritestat[index];
        }
    }
    write(fd, &count, sizeof count);
    for (status = 0; (long)status < MAX_STATUS; ++status) {
        index = headspritestat[status];
        while (index != -1) {
            write(fd, &sprite[index], sizeof *sprite);
            index = nextspritestat[index];
        }
    }
    close(fd);
    result = 0;
done:
    release_map_save_frame();
    finish_save_map(result);
}
