/* Determine whether the neighboring sector leaves enough room for movement.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SectorWord;
typedef struct {
    Dword z, y, x;
    unsigned char before_cross_x[0x14];
    Dword hit_y, hit_x, height;
    Dword max_x;
    Dword before_wall_end;
    Dword wall_end, sector_cursor, delta_y, delta_x;
    Dword min_y, min_x, max_y, mid_y, mid_x, radius, wall_delta_y;
    Dword before_endpoint;
    Dword end_y, end_x, wall_index, start_y, start_x;
    Dword after_endpoints;
    unsigned char blocks;
    unsigned char before_arguments[0x13];
    Dword goal_y;
    SectorWord first_sector;
    Dword wall_distance;
    Dword ceiling_clearance, floor_clearance;
    unsigned char mode;
} ClipLinesFrame;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
extern Dword from_esi(void), from_edi(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern short from_ax(void);
#pragma aux from_ax = "" value [ax] modify exact [];

extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];





extern const volatile char sector[];
extern const volatile short clipsectorlist[], editstatus;
extern Dword from_edx(void);
#pragma aux from_edx = "" value [edx] modify exact [];
extern short dx(short), from_dx(void);
extern unsigned char dh(unsigned char), dl(unsigned char), from_dl(void);
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];

extern long rintersect(long x, long y, long z, long vx, long vy, long vz,
                       long x0, long y0, long x1, long y1,
                       volatile Dword *hit_x, volatile Dword *hit_y, volatile Dword *hit_z);
#pragma aux rintersect parm [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx];
extern long getceilzofslope(long sector, long x, long y);
#pragma aux getceilzofslope parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx edx];
extern long getflorzofslope(long sector, long x, long y);
#pragma aux getflorzofslope parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx edx];

int prepare_clip_neighbor_sector(void)
{
    const volatile short *wall = (const volatile short *)from_esi();
    Dword index = edx(wall[6]);
    Dword offset = eax(index);
    offset = eax(offset << 2);
    offset = eax(offset + index);
    edi((Dword)sector);
    offset = eax(offset << 3);
    edi(from_edi() + offset);
    return editstatus != 0;
}

int find_clip_portal_intersection(void)
{
    volatile ClipLinesFrame frame;
    return rintersect(eax(frame.x), edx(frame.y), 0, ecx(frame.delta_x), ebx(frame.delta_y), 0,
                      edx(frame.start_x), eax(frame.start_y), ecx(frame.end_x), ebx(frame.end_y),
                      &frame.hit_x, &frame.hit_y, &frame.height) != 0;
}

/* The intersection call has already pushed its wall and output arguments. */
void stage_clip_portal_delta_y(void)
{
    struct {
        Dword pushed_arguments[7];
        ClipLinesFrame frame;
    } volatile args;
    ebx(args.frame.delta_y);
}

void stage_clip_portal_delta_x_and_origin(void)
{
    struct {
        Dword pushed_arguments[8];
        ClipLinesFrame frame;
    } volatile args;
    ecx(args.frame.delta_x);
    eax(args.frame.x);
}

void use_clip_origin_for_sampling(void)
{
    volatile ClipLinesFrame frame;
    frame.hit_x = eax(frame.x);
    frame.hit_y = eax(frame.y);
}

void sample_clip_current_floor(void)
{
    volatile ClipLinesFrame frame;
    Dword index = eax(frame.sector_cursor);
    Dword y = ebx(frame.hit_y);
    Dword x = edx(frame.hit_x);
    getflorzofslope(clipsectorlist[index], x, y);
}

void sample_clip_neighbor_floor(void)
{
    volatile ClipLinesFrame frame;
    const volatile short *wall = (const volatile short *)from_esi();
    Dword y = ebx(frame.hit_y);
    frame.height = from_eax();
    getflorzofslope(wall[6], frame.hit_x, y);
}

int clip_neighbor_floor_is_higher(void)
{
    volatile ClipLinesFrame frame;
    Dword floor = edx(frame.height);
    floor = edx(floor - 256);
    return (long)from_eax() < (long)floor;
}

int clip_neighbor_floor_is_parallax(void)
{
    const volatile short *neighbor = (const volatile short *)from_edi();
    dx(neighbor[7]);
    dh(0);
    dl(from_dl() & 1);
    return edx(from_dx()) != 0;
}

int clip_floor_blocks_height(void)
{
    volatile ClipLinesFrame frame;
    Dword clearance = edx(frame.floor_clearance);
    Dword z;
    clearance = edx(clearance - 1);
    z = ecx(frame.z);
    return (long)eax(from_eax() - clearance) <= (long)z;
}

int clip_wall_blocked(void)
{
    volatile ClipLinesFrame frame;
    return frame.blocks != 0;
}

void set_clip_neighbor_blocked(void)
{
    volatile ClipLinesFrame frame;
    frame.blocks = 1;
}

void sample_clip_current_ceiling(void)
{
    volatile ClipLinesFrame frame;
    Dword index = eax(frame.sector_cursor);
    Dword y = ebx(frame.hit_y);
    Dword x = edx(frame.hit_x);
    getceilzofslope(clipsectorlist[index], x, y);
}

void sample_clip_neighbor_ceiling(void)
{
    volatile ClipLinesFrame frame;
    const volatile short *wall = (const volatile short *)from_esi();
    Dword y = ebx(frame.hit_y);
    frame.height = from_eax();
    getceilzofslope(wall[6], frame.hit_x, y);
}

int clip_neighbor_ceiling_is_lower(void)
{
    volatile ClipLinesFrame frame;
    Dword ceiling = edx(frame.height);
    ceiling = edx(ceiling + 256);
    return (long)from_eax() > (long)ceiling;
}

int clip_neighbor_ceiling_is_parallax(void)
{
    const volatile short *neighbor = (const volatile short *)from_edi();
    dx(neighbor[6]);
    dh(0);
    dl(from_dl() & 1);
    return edx(from_dx()) != 0;
}

int clip_ceiling_blocks_height(void)
{
    volatile ClipLinesFrame frame;
    Dword clearance = edx(frame.ceiling_clearance);
    Dword z;
    clearance = edx(clearance - 1);
    z = edi(frame.z);
    return (long)eax(from_eax() + clearance) >= (long)z;
}
