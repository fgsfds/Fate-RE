/* Initialize a hitscan and form the first sector's ceiling slope terms.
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
    unsigned char before_ceiling_limit[0x10];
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
extern short ax(short), dx(short), from_cx(void), from_dx(void);
extern unsigned char al(unsigned char), ah(unsigned char), from_al(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];

int clear_hitscan_sector(void)
{
    volatile HitScanFrame frame;
    volatile short *hit = (volatile short *)eax((Dword)frame.hit_sector);
    *hit = -1;
    return from_cx() >= 0;
}

int hitscan_invalid_sector_result(void)
{
    return -1;
}

void seed_hitscan_outputs_and_sector_list(void)
{
    volatile HitScanFrame frame;
    volatile Dword *hit = (volatile Dword *)eax((Dword)frame.hit_x);
    edx(0);
    *hit = 0x1fffffff;
    hit = (volatile Dword *)eax((Dword)frame.hit_y);
    ebx(1);
    frame.sector_cursor.value = from_edx();
    *hit = 0x1fffffff;
    frame.sector_count = from_ebx();
    clipsectorlist[0] = from_cx();
}

void select_hitscan_sector(void)
{
    volatile HitScanFrame frame;
    Dword cursor = eax(frame.sector_cursor.words.low);
    Dword index, offset;
    ax(clipsectorlist[cursor]);
    index = edx(from_ax());
    frame.sector_index.value = from_eax();
    offset = eax(index);
    offset = eax(offset << 2);
    offset = eax(offset + index);
    edx((Dword)sector);
    offset = eax(offset << 3);
    frame.sector = (const volatile char *)edx(from_edx() + offset);
}

int hitscan_ceiling_is_sloped(void)
{
    volatile HitScanFrame frame;
    const volatile short *sector = (const volatile short *)eax((Dword)frame.sector);
    Dword flags;
    ax(sector[6]);
    ah(0);
    al(from_al() & 2);
    edx(0x3fffffff);
    flags = eax(from_ax());
    frame.ceiling_limit = from_edx();
    return flags != 0;
}

void hitscan_first_ceiling_edge(void)
{
    volatile HitScanFrame frame;
    const volatile short *sector = (const volatile short *)eax((Dword)frame.sector);
    Dword offset = eax(*sector);
    const volatile Dword *first;
    edx((Dword)wall);
    offset = eax(offset << 5);
    first = (const volatile Dword *)edx(from_edx() + offset);
    eax(*(const volatile short *)((const volatile char *)first + 8));
    frame.first_wall = first;
}

int hitscan_ceiling_edge_length_squared(void)
{
    volatile HitScanFrame frame;
    Dword offset = eax(from_eax() << 5);
    const volatile Dword *start = (const volatile Dword *)ebx((Dword)frame.first_wall);
    const volatile Dword *end = (const volatile Dword *)eax(offset + (Dword)wall);
    Dword x0 = edi(start[0]);
    Dword x1 = edx(end[0]);
    Dword y0 = ebx(start[1]);
    Dword y1 = eax(end[1]);
    Dword square;
    y1 = eax(y1 - y0);
    x1 = edx(x1 - x0);
    frame.wall_dy = y1;
    square = eax(x1);
    square = eax(square * from_edx());
    frame.wall_dx = from_edx();
    y1 = edx(frame.wall_dy);
    y1 = edx(y1 * from_edx());
    return (long)eax(square + y1) >= 0;
}

void hitscan_square_distance_absolute(void)
{
    eax(0UL - from_eax());
}

int hitscan_root_has_length(void)
{
    return eax((long)from_eax() >> 10) != 0;
}

void hitscan_ceiling_slope_dividend(void)
{
    volatile HitScanFrame frame;
    const volatile short *sector = (const volatile short *)edx((Dword)frame.sector);
    dx(sector[9]);
    ebx(from_eax());
    eax(from_dx());
    edx(from_eax());
    edx((long)from_edx() >> 17);
    eax(from_eax() << 15);
}

void scale_hitscan_ceiling_edge(void)
{
    volatile HitScanFrame frame;
    Dword x = edx(frame.wall_dx);
    Dword y;
    frame.wall_dx = edx(x * from_eax());
    y = edx(frame.wall_dy);
    y = edx(y * from_eax());
    edi(frame.ray_x);
    ebx(frame.ray_y);
    eax(frame.ray_z);
    ecx(y);
    eax(from_eax() << 8);
    ecx(0UL - from_ecx());
    frame.z_projection = from_eax();
    esi(from_ecx());
    eax(frame.wall_dx);
    frame.wall_dy = from_edx();
}
