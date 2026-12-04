/* Prepare the floor slope and publish ceiling intersections.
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

extern Dword from_edi(void);
#pragma aux from_edi = "" value [edi] modify exact [];
extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];

int hitscan_floor_is_sloped(void)
{
    volatile HitScanFrame frame;
    const volatile short *selected = (const volatile short *)eax((Dword)frame.sector);
    Dword flags;
    ax(selected[7]);
    ah(0);
    al(from_al() & 2);
    edi(0x3fffffff);
    flags = eax(from_ax());
    frame.ceiling_limit = from_edi();
    return flags != 0;
}

int hitscan_floor_edge_length_squared(void)
{
    volatile HitScanFrame frame;
    Dword offset = eax(from_eax() << 5);
    const volatile Dword *start = (const volatile Dword *)ebx((Dword)frame.first_wall);
    const volatile Dword *end = (const volatile Dword *)eax(offset + (Dword)wall);
    Dword x0 = ecx(start[0]);
    Dword x1 = edx(end[0]);
    Dword y0;
    Dword y1;
    x1 = edx(x1 - x0);
    frame.wall_dx = x1;
    x1 = edx(x1 * from_edx());
    y0 = esi(start[1]);
    y1 = eax(end[1]);
    y1 = eax(y1 - y0);
    frame.wall_dy = y1;
    y1 = eax(y1 * from_eax());
    return (long)eax(y1 + x1) >= 0;
}

void hitscan_floor_slope_dividend(void)
{
    volatile HitScanFrame frame;
    const volatile short *selected = (const volatile short *)edx((Dword)frame.sector);
    dx(selected[13]);
    ebx(from_eax());
    eax(from_dx());
    edx(from_eax());
    edx((long)from_edx() >> 17);
    eax(from_eax() << 15);
}

int hitscan_plane_denominator_is_zero(void)
{
    volatile HitScanFrame frame;
    Dword denominator = edx(frame.z_projection);
    denominator = edx(denominator - from_eax());
    frame.plane_denominator = denominator;
    return denominator == 0;
}

void hitscan_project_ceiling_origin(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *selected = (const volatile Dword *)eax((Dword)frame.sector);
    Dword start_z = edx(frame.start_z);
    Dword base_z = eax(selected[1]);
    base_z = eax(base_z - start_z);
    frame.z_projection = eax(base_z << 8);
}

void hitscan_project_floor_origin(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *selected = (const volatile Dword *)eax((Dword)frame.sector);
    Dword start_z = edi(frame.start_z);
    Dword base_z = eax(selected[2]);
    base_z = eax(base_z - start_z);
    frame.z_projection = eax(base_z << 8);
}

void hitscan_slope_projection_inputs(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *first = (const volatile Dword *)eax((Dword)frame.first_wall);
    Dword x = edi(frame.start_x);
    Dword wall_x = ebx(first[0]);
    Dword wall_y = esi(first[1]);
    edi(x - wall_x);
    ebx(frame.start_y);
    eax(frame.wall_dx);
    ebx(from_ebx() - wall_y);
    esi(from_ecx());
    ecx(frame.z_projection);
}

void hitscan_publish_ceiling_hit(void)
{
    volatile HitScanFrame frame;
    volatile short *hit_sector = (volatile short *)edx((Dword)frame.hit_sector);
    Dword index = eax(frame.sector_index.value);
    *hit_sector = (short)index;
    *(volatile short *)eax((Dword)frame.hit_wall) = -1;
    eax((Dword)frame.hit_sprite);
    edx((Dword)frame.hit_x);
    *(volatile short *)from_eax() = -1;
    eax(frame.ceiling_limit);
    *(volatile Dword *)from_edx() = from_eax();
    eax((Dword)frame.hit_y);
    edx((Dword)frame.hit_z);
    *(volatile Dword *)from_eax() = from_ebp();
    eax(frame.ceiling_z);
    *(volatile Dword *)from_edx() = from_eax();
}
