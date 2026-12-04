/* Prepare flat plane intersections and compare candidate distance.
 * Watcom register declarations preserve linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} HitWord;
typedef struct {
    Dword start_z, start_y, start_x;
    unsigned char before_z_projection[0x28];
    Dword z_projection, before_plane_denominator, plane_denominator;
    const volatile char *sector;
    unsigned char before_wall_dy[0xc];
    Dword wall_dy, wall_dx;
    const volatile Dword *first_wall;
    Dword ceiling_z;
    unsigned char before_ceiling_limit[0xc];
    Dword ceiling_limit, before_sector_index;
    HitWord sector_index;
    Dword sector_count;
    HitWord sector_cursor;
    unsigned char before_ray[0x10];
    Dword ray_x, ray_y, ray_z;
    volatile short *hit_sector, *hit_wall, *hit_sprite;
    volatile Dword *hit_x, *hit_y, *hit_z;
} HitScanFrame;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
extern short from_ax(void);
#pragma aux from_ax = "" value [ax] modify exact [];

extern const volatile char sector[], wall[];
extern volatile short clipsectorlist[];
extern short ax(short), dx(short), from_dx(void);
extern unsigned char al(unsigned char), ah(unsigned char), from_al(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];

extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern Dword from_edi(void), from_esi(void);
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];

int hitscan_points_toward_flat_ceiling(void)
{
    volatile HitScanFrame frame;
    return (long)ebx(frame.ray_z) < 0;
}

int hitscan_starts_below_ceiling(void)
{
    volatile HitScanFrame frame;
    const volatile long *sector = (const volatile long *)edx((Dword)frame.sector);
    long z = eax(frame.start_z);
    long ceiling = ecx(sector[1]);
    return z >= ceiling;
}

int hitscan_starts_above_floor(void)
{
    volatile HitScanFrame frame;
    const volatile long *sector = (const volatile long *)edx((Dword)frame.sector);
    long z = eax(frame.start_z);
    long floor = ebx(sector[2]);
    return z <= floor;
}

int hitscan_flat_ceiling_range(void)
{
    volatile HitScanFrame frame;
    Dword difference;
    Dword half;
    frame.ceiling_z = from_ecx();
    difference = ecx(from_ecx() - from_eax());
    half = eax(difference);
    edx(from_ebx());
    half = eax((long)half >> 1);
    edx(0UL - from_edx());
    return (long)half >= 0;
}

int hitscan_flat_floor_range(void)
{
    volatile HitScanFrame frame;
    Dword floor = ecx(from_ebx());
    Dword difference = ecx(floor - from_eax());
    Dword half = eax(difference);
    edi(frame.ray_z);
    half = eax((long)half >> 1);
    frame.ceiling_z = from_ebx();
    return (long)half >= 0;
}

void hitscan_prepare_plane_dividend(void)
{
    eax(from_ecx());
    edx(from_eax());
    edx((long)from_edx() >> 2);
    eax(from_eax() << 30);
}

void hitscan_prepare_plane_projection_x(void)
{
    volatile HitScanFrame frame;
    ebx(from_eax());
    eax(frame.ray_x);
}

void hitscan_accumulate_plane_projection_x(void)
{
    volatile HitScanFrame frame;
    Dword x = edx(frame.start_x);
    x = edx(x + from_eax());
    eax(frame.ray_y);
    frame.ceiling_limit = x;
}

void hitscan_accumulate_plane_projection_z(void)
{
    volatile HitScanFrame frame;
    Dword z = edx(frame.start_z);
    frame.ceiling_z = edx(z + from_eax());
}

int hitscan_candidate_x_distance_sign(void)
{
    volatile HitScanFrame frame;
    Dword x = eax(frame.ceiling_limit);
    Dword origin = edi(frame.start_x);
    x = eax(x - origin);
    ebx(frame.start_y);
    return (long)x >= 0;
}

int hitscan_candidate_y_distance_sign(void)
{
    edx(from_eax());
    eax(from_ebp());
    return (long)eax(from_eax() - from_ebx()) >= 0;
}

int hitscan_best_x_distance_sign(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *best = (const volatile Dword *)eax((Dword)frame.hit_x);
    Dword x = eax(*best);
    return (long)eax(x - from_edi()) >= 0;
}

int hitscan_best_y_distance_sign(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *best;
    Dword y;
    edx(from_eax());
    best = (const volatile Dword *)eax((Dword)frame.hit_y);
    esi(frame.start_y);
    y = eax(*best);
    return (long)eax(y - from_esi()) >= 0;
}

int hitscan_candidate_is_nearer(void)
{
    long distance = eax(from_eax() + from_edx());
    return (long)from_ebx() < distance;
}
