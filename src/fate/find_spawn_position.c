/* Select a random sector and try its vertex centroid as a spawn point. */
#pragma pack(1)
typedef struct {
    short first_wall, wall_count;
    long ceiling, floor;
    short ceiling_flags, floor_flags;
    char rest[18];
    short lotag, hitag, extra;
} SpawnSector;
typedef struct {
    long x, y;
    char rest[24];
} SpawnWall;
#pragma pack()

typedef char CheckSpawnSector[sizeof(SpawnSector) == 40 ? 1 : -1];
typedef char CheckSpawnWall[sizeof(SpawnWall) == 32 ? 1 : -1];

extern SpawnSector sector[];
extern SpawnWall wall[];
extern short numsectors;
extern int krand(void);
#pragma aux krand modify exact [eax];
extern int inside(long, long, int);
#pragma aux inside parm [eax] [edx] [ebx] modify exact [eax];
extern int pushmove(long *, long *, long *, short *, long, long, long, long);
#pragma aux pushmove parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

/* Build uses the signed middle 32 bits of a 64-bit product. */
extern long mulscale16(long, long);
#pragma aux mulscale16 = "imul ebx" "shrd eax,edx,16" \
    parm nomemory [eax] [ebx] value [eax] modify exact [eax edx];

/* Empty identities constrain the Watcom register allocation. */
extern int in_ecx(int);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];

extern int in_edx(int);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];

extern short in_dx(short);
#pragma aux in_dx = "" parm [dx] value [dx] modify exact [];

extern long in_eax(long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];

extern long in_ebx(long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];

void find_spawn_position(long *out_x, long *out_y, short *out_sector)
{
    long x, y, z;
    long max_x, max_y, min_x, min_y;
    int budget, vertices;
    short end, first, room, i, pick;

    for (budget = 256; budget >= 0; --budget) {
        /* Filtering the sample does not spend one of the 257 attempts.
         * pushmove can update room through its argument. */
        do {
            pick = (short)mulscale16(krand(), in_dx(numsectors));
            room = pick;
        } while ((long)((unsigned long)sector[pick].ceiling + 2048UL) >= sector[pick].floor ||
                 (in_ecx((short)(sector[pick].hitag & 255)) | in_edx(sector[pick].lotag)) ||
                 in_edx(in_dx(in_dx(sector[pick].floor_flags) & 1)));

        first = sector[pick].first_wall;
        end = first + sector[pick].wall_count;
        if (end <= first)
            continue;

        /* Preserve 32-bit wrap when summing and comparing coordinates. */
        y = x = 0;
        min_y = min_x = in_ecx(2147483647L);
        max_y = max_x = -2147483647L - 1;
        for (i = first; i < end; ++i) {
            x = (long)((unsigned long)x + (unsigned long)in_eax(wall[i].x));
            y = (long)((unsigned long)y + (unsigned long)in_eax(wall[i].y));
            if (min_x > wall[i].x)
                min_x = wall[i].x;
            if (max_x < wall[i].x)
                max_x = wall[i].x;
            if (min_y > wall[i].y)
                min_y = wall[i].y;
            if (max_y < wall[i].y)
                max_y = wall[i].y;
        }
        if ((long)((unsigned long)max_x - (unsigned long)min_x) <= 256 ||
            (long)((unsigned long)max_y - (unsigned long)min_y) <= 256)
            continue;

        vertices = in_ebx(end) - first;
        x /= vertices;
        y /= vertices;
        if (!inside(x, y, room))
            continue;
        z = (long)((unsigned long)sector[room].floor - 8192UL);
        if (pushmove(&x, &y, &z, &room, 128, 1024, 1024, 0) < 0)
            continue;

        *out_x = x;
        *out_y = y;
        *out_sector = room;
        break;
    }
}
