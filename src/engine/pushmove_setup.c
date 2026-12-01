/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
/* Adapted from the pinned vanilla Build ENGINE.C and BUILD.H. */

#pragma pack(push, 1)
typedef struct {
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

typedef struct {
    long x, y;
    short point2, nextwall, nextsector, cstat;
    short picnum, overpicnum;
    signed char shade;
    char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} walltype;
#pragma pack(pop)

typedef char sector_size_is_40[sizeof(sectortype) == 40 ? 1 : -1];
typedef char wall_size_is_32[sizeof(walltype) == 32 ? 1 : -1];

extern sectortype sector[];
extern walltype wall[];
extern short clipsectorlist[], clipsectnum, sintable[];

extern int clipinsidebox(long x, long y, long wall_index, long radius);
#pragma aux clipinsidebox parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern long getflorzofslope(long sector_num, long x, long y);
#pragma aux getflorzofslope parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx edx];
extern long getceilzofslope(long sector_num, long x, long y);
#pragma aux getceilzofslope parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx edx];
extern long getangle(long dx, long dy);
#pragma aux getangle parm [eax] [edx] value [eax] modify exact [eax ebx ecx edx];
extern void updatesector(long x, long y, short *sect);
#pragma aux updatesector parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx];

#pragma aux pushmove_setup parm [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx];

/* The pinned DOS target has 32-bit longs and a two's-complement representation. */
#define U32(value) ((unsigned long)(value))
#define S32(value) ((long)(value))
#define ADD(a, b) S32(U32(a) + U32(b))
#define SUB(a, b) S32(U32(a) - U32(b))

/* These software helpers preserve the caller's live ECX and GS. */
#pragma aux divscale30 parm [eax] [ebx] value [eax] modify exact [eax ebx edx];
#pragma aux mulscale30 parm [eax] [ebx] value [eax] modify exact [eax ebx edx];

/* Keep the two nonvolatile position pointer registers at the known ABI. */
extern long *keep_x(long *);
#pragma aux keep_x = "" parm [esi] value [esi] modify exact [];
extern long *keep_y(long *);
#pragma aux keep_y = "" parm [edi] value [edi] modify exact [];
/* With 0 < numerator < divisor <= LONG_MAX, doubling the remainder fits. */
static unsigned long divscale30(unsigned long numerator, unsigned long divisor)
{
    unsigned long quotient = 0;
    int bit;

    for (bit = 0; bit < 30; ++bit) {
        numerator <<= 1;
        quotient <<= 1;
        if (numerator >= divisor) {
            numerator -= divisor;
            ++quotient;
        }
    }
    return quotient;
}

/* Form the unsigned product in two words, then correct its signed high word. */
static long mulscale30(long value, unsigned long fraction)
{
    unsigned long value_lo = U32(value) & 0xffff;
    unsigned long value_hi = U32(value) >> 16;
    unsigned long fraction_lo = fraction & 0xffff;
    unsigned long fraction_hi = fraction >> 16;
    unsigned long lo = value_lo * fraction_lo;
    unsigned long cross = value_hi * fraction_lo + (lo >> 16);
    unsigned long mid = value_lo * fraction_hi + (cross & 0xffff);
    unsigned long hi = value_hi * fraction_hi + (cross >> 16) + (mid >> 16);

    lo = (lo & 0xffff) | (mid << 16);
    if (value < 0)
        hi -= fraction;
    return S32((hi << 2) | (lo >> 30));
}

/* These four live objects occupy the original frame prefix. */
typedef struct {
    long near_height;
    long pass_status;
    short *sector_num;
    long *z;
} push_live_prefix;

typedef char push_live_prefix_size[sizeof(push_live_prefix) == 16 ? 1 : -1];

int pushmove_setup(long *x, long *y, long *z, short *sect,
             long radius, long ceiling_clearance, long floor_clearance, int clip_type)
{
    const sectortype *current, *neighbor;
    const walltype *edge, *other_end;
    long wall_index, scan, dx, dy, dot, length_squared, far_height;
    long push_x, push_y, angle, blocked, direction, attempts;
    unsigned long fraction;
    short startwall, endwall, clip_index;
    unsigned char nudges_left;
    volatile push_live_prefix homes;

    x = keep_x(x);
    y = keep_y(y);
    homes.z = z;
    homes.sector_num = sect;
    if (*sect < 0)
        return -1;

    attempts = 32;
    direction = 1;
    do {
        homes.pass_status = 0;
        clip_index = 0;
        clipsectorlist[0] = *homes.sector_num;
        clipsectnum = 1;
        do {
            current = &sector[clipsectorlist[clip_index]];
            if (direction > 0) {
                startwall = current->wallptr;
                endwall = (short)(startwall + current->wallnum);
            } else {
                endwall = current->wallptr;
                startwall = (short)(endwall + current->wallnum);
            }

            for (wall_index = startwall, edge = &wall[startwall]; wall_index != endwall;
                 wall_index += direction, edge += direction) {
                if (clipinsidebox(*x, *y, (short)wall_index, SUB(radius, 4)) != 1)
                    continue;

                blocked = 0;
                if (edge->nextsector < 0)
                    blocked = 1;
                if ((unsigned char)clip_type == 0 && (edge->cstat & 1))
                    blocked = 1;
                if ((unsigned char)clip_type == 1 && (edge->cstat & 64))
                    blocked = 1;

                if (!blocked) {
                    neighbor = &sector[edge->nextsector];
                    other_end = &wall[edge->point2];
                    dx = SUB(other_end->x, edge->x);
                    dy = SUB(other_end->y, edge->y);
                    dot = S32(U32(dx) * U32(SUB(*x, edge->x)) +
                              U32(dy) * U32(SUB(*y, edge->y)));
                    if (dot <= 0) {
                        fraction = 0;
                    } else {
                        length_squared = S32(U32(dx) * U32(dx) + U32(dy) * U32(dy));
                        if (dot >= length_squared)
                            fraction = 1UL << 30;
                        else
                            fraction = divscale30(dot, length_squared);
                    }
                    dx = ADD(edge->x, mulscale30(dx, fraction));
                    dy = ADD(edge->y, mulscale30(dy, fraction));

                    homes.near_height = getflorzofslope(clipsectorlist[clip_index], dx, dy);
                    far_height = getflorzofslope(edge->nextsector, dx, dy);
                    if (far_height < SUB(homes.near_height, 256) && !(neighbor->floorstat & 1))
                        if (*homes.z >= SUB(far_height, SUB(floor_clearance, 1)))
                            blocked = 1;

                    homes.near_height = getceilzofslope(clipsectorlist[clip_index], dx, dy);
                    far_height = getceilzofslope(edge->nextsector, dx, dy);
                    if (far_height > ADD(homes.near_height, 256) && !(neighbor->ceilingstat & 1))
                        if (*homes.z <= ADD(far_height, SUB(ceiling_clearance, 1)))
                            blocked = 1;
                }

                if (blocked) {
                    other_end = &wall[edge->point2];
                    angle = getangle(SUB(other_end->x, edge->x), SUB(other_end->y, edge->y));
                    push_x = sintable[(angle + 1024) & 2047] >> 11;
                    push_y = sintable[(angle + 512) & 2047] >> 11;
                    nudges_left = 16;
                    do {
                        *x = ADD(*x, push_x);
                        *y = ADD(*y, push_y);
                        if (--nudges_left == 0)
                            break;
                    } while (clipinsidebox(*x, *y, (short)wall_index, SUB(radius, 4)));

                    homes.pass_status = -1;
                    if (--attempts <= 0)
                        return homes.pass_status;
                    updatesector(*x, *y, homes.sector_num);
                } else {
                    for (scan = clipsectnum - 1; scan >= 0; --scan)
                        if (edge->nextsector == clipsectorlist[scan])
                            break;
                    if (scan < 0)
                        clipsectorlist[clipsectnum++] = edge->nextsector;
                }
            }
            ++clip_index;
        } while (clip_index < clipsectnum);
        direction = -direction;
    } while (homes.pass_status);
    return homes.pass_status;
}

