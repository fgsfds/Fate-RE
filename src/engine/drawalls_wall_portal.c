/* Classify a portal and tighten the upper clip edge when it needs no wall.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    long wall_list, ceiling_z, floor_z;
    short ceiling_flags, floor_flags, ceiling_tile, ceiling_slope;
    unsigned char before_floor_slope[6];
    short floor_slope;
} PortalSector;
typedef struct {
    unsigned char before_sector[0x24];
    const volatile PortalSector *sector;
    unsigned char before_neighbor[4];
    const volatile PortalSector *neighbor;
    long left;
    unsigned char before_wall[8];
    const volatile unsigned char *wall;
    long scan;
    unsigned char before_closed[0xc];
    unsigned char closed;
    unsigned char before_ceiling_flags[7];
    unsigned char ceiling_flags;
} PortalFrame;

extern volatile short masked_wall_count, masked_wall_scans[], visible_columns;
extern volatile long occluder_count, occluded_scans[];
extern volatile unsigned char occlusion_type[];
extern volatile short upper_plane_edge[], lower_clip_edge[];
extern const volatile short upper_clip_edge[];

extern Dword eax(Dword), edx(Dword), esi(Dword), edi(Dword), ebx(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
extern Dword from_eax(void), from_edx(void), from_esi(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern short ax(short), bx(short), dx(short), read_ax(void), read_bx(void), read_dx(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux read_ax = "" value [ax] modify exact [];
#pragma aux read_bx = "" value [bx] modify exact [];
#pragma aux read_dx = "" value [dx] modify exact [];
extern unsigned char al(unsigned char), ah(unsigned char), ch(unsigned char), dl(unsigned char), read_al(void);
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux ch = "" parm [ch] value [ch] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux read_al = "" value [al] modify exact [];
extern void portal_frame(volatile PortalFrame *);
#pragma aux portal_frame = "" parm [edi] modify exact [];

int portal_neighbor_flat_height(void)
{
    volatile PortalFrame frame;
    const volatile PortalSector *top, *bottom;
    long ceiling_z;
    portal_frame(&frame);
    top = (const volatile PortalSector *)eax((Dword)frame.neighbor);
    bottom = (const volatile PortalSector *)edx((Dword)frame.neighbor);
    ceiling_z = eax(top->ceiling_z);
    return ceiling_z == bottom->floor_z;
}

int portal_neighbor_has_slopes(void)
{
    volatile PortalFrame frame;
    const volatile PortalSector *neighbor;
    Dword ceiling, floor;
    portal_frame(&frame);
    neighbor = (const volatile PortalSector *)eax((Dword)frame.neighbor);
    ceiling = edx(((const volatile PortalSector *)from_edx())->ceiling_flags);
    floor = eax(neighbor->floor_flags);
    return (eax(floor | ceiling) & 2) != 0;
}

void portal_compare_slopes(void)
{
    volatile PortalFrame frame;
    const volatile PortalSector *ceiling, *floor;
    short a, b;
    portal_frame(&frame);
    ceiling = (const volatile PortalSector *)eax((Dword)frame.neighbor);
    floor = (const volatile PortalSector *)edx((Dword)frame.neighbor);
    a = ax(ceiling->ceiling_slope);
    b = bx(floor->floor_slope);
    frame.closed = al(a == b);
}

void clear_portal_closed(void)
{
    volatile PortalFrame frame;
    portal_frame(&frame);
    frame.closed = ch(0);
}

int portal_is_closed(void)
{
    volatile PortalFrame frame;
    portal_frame(&frame);
    return frame.closed != 0;
}

void record_closed_portal(void)
{
    volatile PortalFrame frame;
    Dword count, scan;
    unsigned char type;
    portal_frame(&frame);
    count = eax(occluder_count);
    scan = edx(frame.scan);
    occluded_scans[count] = scan;
    count = eax(count + 1);
    type = dl(0);
    occluder_count = count;
    occlusion_type[count - 1] = type;
}

int portal_wall_is_masked(void)
{
    volatile PortalFrame frame;
    const volatile unsigned char *wall;
    portal_frame(&frame);
    wall = (const volatile unsigned char *)eax((Dword)frame.wall);
    ax(*(const volatile short *)(wall + 14));
    ah(0);
    al(read_al() & 16);
    return eax(read_ax()) != 0;
}

void queue_masked_portal_wall(void)
{
    volatile PortalFrame frame;
    Dword index, increment, scan;
    portal_frame(&frame);
    dx(masked_wall_count);
    scan = ebx(frame.scan);
    index = eax(read_dx());
    increment = edx(from_edx() + 1);
    masked_wall_scans[index] = bx(scan);
    masked_wall_count = dx(increment);
}

int own_ceiling_is_parallax(void)
{
    volatile PortalFrame frame;
    portal_frame(&frame);
    return eax(al(al(frame.ceiling_flags) & 1)) != 0;
}

int neighbor_ceiling_is_parallax(void)
{
    volatile PortalFrame frame;
    const volatile PortalSector *neighbor;
    portal_frame(&frame);
    neighbor = (const volatile PortalSector *)eax((Dword)frame.neighbor);
    ax(neighbor->ceiling_flags);
    ah(0);
    al(read_al() & 1);
    return eax(read_ax()) != 0;
}

int portal_ceiling_above_own(void)
{
    volatile PortalFrame frame;
    const volatile PortalSector *neighbor, *sector;
    long ceiling;
    portal_frame(&frame);
    neighbor = (const volatile PortalSector *)eax((Dword)frame.neighbor);
    sector = (const volatile PortalSector *)edx((Dword)frame.sector);
    ceiling = eax(neighbor->ceiling_z);
    return ceiling <= sector->ceiling_z;
}

int portal_ceiling_uses_slopes(void)
{
    volatile PortalFrame frame;
    const volatile PortalSector *neighbor;
    Dword own, other;
    portal_frame(&frame);
    edx(0);
    neighbor = (const volatile PortalSector *)eax((Dword)frame.neighbor);
    dl(frame.ceiling_flags);
    other = eax(neighbor->ceiling_flags);
    own = from_edx();
    return (eax(other | own) & 2) != 0;
}

void start_portal_top_clip(void)
{
    volatile PortalFrame frame;
    portal_frame(&frame);
    esi(frame.left);
}


int portal_column_clip_open(void)
{
    Dword offset = edi(from_esi() * 2);
    short top = ax(*(const volatile short *)((const volatile unsigned char *)upper_plane_edge + offset));
    short bottom = bx(*(const volatile short *)((const volatile unsigned char *)lower_clip_edge + offset));
    return top <= bottom;
}

int portal_column_raises_top(void)
{
    Dword offset = from_edi();
    short top = ax(*(const volatile short *)((const volatile unsigned char *)upper_clip_edge + offset));
    return top > *(const volatile short *)((const volatile unsigned char *)upper_plane_edge + offset);
}

void apply_portal_upper_clip(void)
{
    Dword offset = from_edi();
    short top = read_ax();
    *(volatile short *)((volatile unsigned char *)upper_plane_edge + offset) = top;
    if (top > read_bx())
        --visible_columns;
}
