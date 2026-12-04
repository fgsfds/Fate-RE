/* Walk sector walls, publish wall hits, and queue open portals.
 * Watcom register declarations preserve linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} HitWord;
typedef struct {
    Dword start_z, start_y, start_x;
    unsigned char before_portal_floor[0x14];
    Dword portal_floor_z, portal_ceiling_z, wall_hit_z, wall_hit_y, wall_hit_x;
    Dword z_projection, before_plane_denominator, plane_denominator;
    const volatile char *sector;
    unsigned char before_wall_dy[0xc];
    Dword wall_dy, wall_dx;
    const volatile Dword *first_wall;
    Dword before_sprite_flags, sprite_flags, wall_index, wall_end_x;
    Dword wall_start_x, wall_end_index;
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
extern short ax(short), dx(short), from_cx(void), from_dx(void);
extern unsigned char al(unsigned char), ah(unsigned char), from_al(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];

extern Dword from_edi(void), from_esi(void);
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
extern short di(short), from_di(void);
#pragma aux di = "" parm [di] value [di] modify exact [];
#pragma aux from_di = "" value [di] modify exact [];

void hitscan_seed_sector_wall_loop(void)
{
    volatile HitScanFrame frame;
    const volatile short *a = (const volatile short *)eax((Dword)frame.sector);
    const volatile short *b = (const volatile short *)edx((Dword)frame.sector);
    Dword index;
    ax(a[0]);
    dx(b[1]);
    frame.wall_end_index = edx(from_edx() + from_eax());
    index = eax(from_ax());
    edx((Dword)wall);
    frame.wall_index = index;
    index = eax(index << 5);
    frame.first_wall = (const volatile Dword *)edx(from_edx() + index);
}

void hitscan_wall_next_endpoint(void)
{
    volatile HitScanFrame frame;
    const volatile char *start = (const volatile char *)eax((Dword)frame.first_wall);
    Dword index = eax(*(const volatile short *)(start + 8));
    edi((Dword)wall);
    index = eax(index << 5);
    edi(from_edi() + index);
}

void hitscan_wall_first_facing_product(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *start = (const volatile Dword *)eax((Dword)frame.first_wall);
    Dword start_x = eax(start[0]);
    Dword origin_y = ebx(frame.start_y);
    const volatile Dword *end = (const volatile Dword *)from_edi();
    Dword end_x, wall_x, origin_x, end_y;
    frame.wall_start_x = start_x;
    end_x = eax(end[0]);
    wall_x = edx(frame.wall_start_x);
    frame.wall_end_x = end_x;
    origin_x = eax(frame.start_x);
    end_y = edi(end[1]);
    wall_x = edx(wall_x - origin_x);
    end_y = eax(end_y);
    end_y = eax(end_y - origin_y);
    wall_x = ebx(wall_x);
    ebx(wall_x * end_y);
}

int hitscan_wall_has_neighbor(void)
{
    volatile HitScanFrame frame;
    const volatile short *wall = (const volatile short *)edi((Dword)frame.first_wall);
    di(wall[6]);
    return from_di() >= 0;
}

int hitscan_wall_blocks_ray(void)
{
    volatile HitScanFrame frame;
    const volatile short *wall = (const volatile short *)eax((Dword)frame.first_wall);
    ax(wall[7]);
    ah(0);
    al(from_al() & 64);
    return eax(from_ax()) != 0;
}

void hitscan_publish_wall_hit(void)
{
    volatile HitScanFrame frame;
    volatile short *sector = (volatile short *)edx((Dword)frame.hit_sector);
    *sector = (short)eax(frame.sector_index.value);
    edx((Dword)frame.hit_wall);
    eax(frame.wall_index);
    *(volatile short *)from_edx() = from_ax();
    *(volatile short *)eax((Dword)frame.hit_sprite) = -1;
    edx((Dword)frame.hit_x);
    eax(frame.wall_hit_x);
    *(volatile Dword *)from_edx() = from_eax();
    edx((Dword)frame.hit_y);
    eax(frame.wall_hit_y);
    *(volatile Dword *)from_edx() = from_eax();
    edx((Dword)frame.hit_z);
    eax(frame.wall_hit_z);
    *(volatile Dword *)from_edx() = from_eax();
}

int hitscan_wall_hit_above_portal(void)
{
    volatile HitScanFrame frame;
    long z = eax(frame.wall_hit_z);
    return z <= (long)frame.portal_ceiling_z;
}

int hitscan_wall_hit_below_portal(void)
{
    volatile HitScanFrame frame;
    return (long)from_eax() >= (long)frame.portal_floor_z;
}

void hitscan_enqueue_portal_sector(void)
{
    volatile HitScanFrame frame;
    Dword count = ebx(frame.sector_count);
    Dword index = eax((short)frame.sector_count);
    count = ebx(count + 1);
    clipsectorlist[index] = from_di();
    frame.sector_count = count;
}

void hitscan_advance_wall(void)
{
    volatile HitScanFrame frame;
    Dword index = esi(frame.wall_index);
    Dword pointer = edi((Dword)frame.first_wall);
    index = esi(index + 1);
    pointer = edi(pointer + 32);
    frame.wall_index = index;
    frame.first_wall = (const volatile Dword *)pointer;
}

int hitscan_has_another_wall(void)
{
    volatile HitScanFrame frame;
    long end = eax((short)frame.wall_end_index);
    return end > (long)frame.wall_index;
}

extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];

int hitscan_wall_other_facing_product(void)
{
    volatile HitScanFrame frame;
    Dword end_x = edx(frame.wall_end_x);
    Dword start_y = eax(from_ebp());
    end_x = edx(end_x - from_ecx());
    start_y = eax(start_y - from_esi());
    return (long)from_ebx() >= (long)eax(start_y * end_x);
}

int hitscan_wall_candidate_x_distance_sign(void)
{
    volatile HitScanFrame frame;
    Dword hit_x = eax(frame.wall_hit_x);
    Dword start_x = ecx(frame.start_x);
    return (long)eax(hit_x - start_x) >= 0;
}

int hitscan_wall_candidate_y_distance_sign(void)
{
    volatile HitScanFrame frame;
    edx(from_eax());
    return (long)eax(eax(frame.wall_hit_y) - from_esi()) >= 0;
}

int hitscan_wall_best_x_distance_sign(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *best = (const volatile Dword *)eax((Dword)frame.hit_x);
    Dword hit_x = eax(*best);
    return (long)eax(hit_x - from_ecx()) >= 0;
}

int hitscan_wall_best_y_distance_sign(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *best;
    edx(from_eax());
    best = (const volatile Dword *)eax((Dword)frame.hit_y);
    return (long)eax(eax(*best) - from_esi()) >= 0;
}

long hitscan_wall_queue_search_begin(void)
{
    volatile HitScanFrame frame;
    return (long)eax((short)frame.sector_count);
}

int hitscan_wall_queue_search_hit(void)
{
    return from_di() == clipsectorlist[from_eax()];
}

int hitscan_wall_queue_search_step(void)
{
    return (long)eax(from_eax() - 1) >= 0;
}

int hitscan_wall_queue_search_missed(void)
{
    return (long)from_eax() < 0;
}
