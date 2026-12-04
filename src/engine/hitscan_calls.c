/* Check plane containment and sample adjacent portal heights.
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

extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];

extern int inside(Dword x, Dword y, int sector);
#pragma aux inside parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx ecx edx];

extern void getzsofslope(int sector, Dword x, Dword y,
                        volatile Dword *ceiling, volatile Dword *floor);
#pragma aux getzsofslope parm [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

int hitscan_plane_candidate_is_inside(void)
{
    volatile HitScanFrame frame;
    int sector = ebx(frame.sector_index.words.low);
    Dword x = eax(frame.wall_start_x);
    return inside(x, edx(from_ebp()), sector) != 0;
}

void hitscan_read_portal_slopes(void)
{
    volatile HitScanFrame frame;
    ebx(frame.wall_hit_y);
    edx(frame.wall_hit_x);
    getzsofslope(from_di(), from_edx(), from_ebx(),
                 &frame.portal_ceiling_z, &frame.portal_floor_z);
}

Dword hitscan_wall_ray_origin_y(void)
{
    return edx(from_esi());
}

long hitscan_return_success(void)
{
    return 0;
}
