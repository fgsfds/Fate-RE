/* Tighten the lower portal edge and prepare an exposed lower wall.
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
    unsigned char before_sector_id[0x1c];
    long sector_id, neighbor_id;
    const volatile PortalSector *sector;
    long wall_id;
    const volatile PortalSector *neighbor;
    long left;
    unsigned char before_wall[8];
    const volatile unsigned char *wall;
    long scan, edge;
    unsigned char before_floor_flags[4];
    unsigned char floor_flags;
    unsigned char before_closed[3];
    unsigned char closed;
    unsigned char before_ceiling_flags[7];
    unsigned char ceiling_flags;
} PortalFrame;

extern volatile short masked_wall_count, masked_wall_scans[], visible_columns;
extern volatile long occluder_count, occluded_scans[];
extern volatile unsigned char occlusion_type[];
extern volatile short upper_plane_edge[], lower_clip_edge[];
extern const volatile short upper_clip_edge[], lower_plane_edge[];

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

extern volatile short projected_bottom[], selected_sector, selected_wall, selected_kind, picking_state;
extern const volatile long picking_x, picking_y;
extern void wallmost(volatile short *, long, long, long);
extern Dword ecx(Dword);
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
extern short cx(short), si(short), read_cx(void), read_si(void);
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
#pragma aux si = "" parm [si] value [si] modify exact [];
#pragma aux read_cx = "" value [cx] modify exact [];
#pragma aux read_si = "" value [si] modify exact [];
extern unsigned char cl(unsigned char);
#pragma aux cl = "" parm [cl] value [cl] modify exact [];

int own_floor_is_parallax(void)
{
    volatile PortalFrame frame;
    portal_frame(&frame);
    return eax(al(al(frame.floor_flags) & 1)) != 0;
}

int neighbor_floor_is_parallax(void)
{
    volatile PortalFrame frame;
    const volatile PortalSector *neighbor;
    portal_frame(&frame);
    neighbor = (const volatile PortalSector *)eax((Dword)frame.neighbor);
    ax(neighbor->floor_flags);
    ah(0);
    al(read_al() & 1);
    return eax(read_ax()) != 0;
}

int portal_floor_below_own(void)
{
    volatile PortalFrame frame;
    const volatile PortalSector *neighbor, *sector;
    long floor_z;
    portal_frame(&frame);
    neighbor = (const volatile PortalSector *)eax((Dword)frame.neighbor);
    sector = (const volatile PortalSector *)edx((Dword)frame.sector);
    floor_z = eax(neighbor->floor_z);
    return floor_z >= sector->floor_z;
}

int portal_floor_uses_slopes(void)
{
    volatile PortalFrame frame;
    const volatile PortalSector *neighbor;
    Dword own, other;
    portal_frame(&frame);
    edx(0);
    neighbor = (const volatile PortalSector *)eax((Dword)frame.neighbor);
    dl(frame.floor_flags);
    other = eax(neighbor->floor_flags);
    own = from_edx();
    return (eax(other | own) & 2) != 0;
}

int portal_bottom_clip_open(void)
{
    Dword offset = edi(from_esi() * 2);
    short top = ax(*(const volatile short *)((const volatile unsigned char *)upper_plane_edge + offset));
    short bottom = dx(*(const volatile short *)((const volatile unsigned char *)lower_clip_edge + offset));
    return top <= bottom;
}

int portal_column_lowers_bottom(void)
{
    Dword offset = from_edi();
    short bottom = ax(*(const volatile short *)((const volatile unsigned char *)lower_plane_edge + offset));
    return bottom < read_dx();
}

void apply_portal_lower_clip(void)
{
    Dword offset = from_edi();
    short top, bottom = read_ax();
    *(volatile short *)((volatile unsigned char *)lower_clip_edge + offset) = bottom;
    top = ax(*(const volatile short *)((const volatile unsigned char *)upper_plane_edge + offset));
    if (top > *(const volatile short *)((const volatile unsigned char *)lower_clip_edge + offset))
        --visible_columns;
}

void set_portal_floor_profile_type(void)
{
    cl(2);
}

void offset_portal_floor_profile_source(void)
{
    esi(from_esi() + (Dword)lower_clip_edge);
}

void project_portal_floor_edge(void)
{
    volatile PortalFrame frame;
    Dword neighbor, scan, direction;
    volatile short *edge;
    portal_frame(&frame);
    direction = ecx(1);
    neighbor = ebx(frame.neighbor_id);
    scan = edx(frame.scan);
    edge = (volatile short *)eax((Dword)projected_bottom);
    wallmost(edge, scan, neighbor, direction);
    frame.edge = eax(frame.left);
}

int portal_floor_edge_in_range(void)
{
    volatile PortalFrame frame;
    Dword column;
    portal_frame(&frame);
    column = edi(frame.edge);
    return (long)from_ebp() >= (long)column;
}

void clamp_portal_floor_edge(void)
{
    Dword offset = esi(from_edi() * 2UL);
    short floor_z = ax(*(const volatile short *)((const volatile unsigned char *)projected_bottom + offset));
    short ceiling = dx(*(const volatile short *)((const volatile unsigned char *)upper_clip_edge + offset));
    if (floor_z < ceiling)
        *(volatile short *)((volatile unsigned char *)projected_bottom + offset) = ceiling;
}

int cursor_after_lower_portal_start(void)
{
    volatile PortalFrame frame;
    Dword x, left;
    portal_frame(&frame);
    left = edx(frame.left);
    x = eax(picking_x);
    return (long)x >= (long)left;
}

int cursor_below_lower_portal_edge(void)
{
    Dword x = from_eax();
    Dword y = ecx(picking_y);
    Dword edge = eax(projected_bottom[x]);
    return (long)edge <= (long)y;
}

int lower_portal_uses_other_texture(void)
{
    volatile PortalFrame frame;
    const volatile unsigned char *wall;
    portal_frame(&frame);
    wall = (const volatile unsigned char *)eax((Dword)frame.wall);
    ax(*(const volatile short *)(wall + 14));
    ah(0);
    al(read_al() & 2);
    return (long)eax(read_ax()) > 0;
}

void publish_lower_portal_pick(void)
{
    volatile PortalFrame frame;
    Dword sector, wall;
    portal_frame(&frame);
    sector = eax(frame.sector_id);
    selected_sector = ax(sector);
    wall = eax(frame.wall_id);
    selected_wall = ax(wall);
}

void select_opposite_portal_wall(void)
{
    volatile PortalFrame frame;
    const volatile unsigned char *wall;
    portal_frame(&frame);
    wall = (const volatile unsigned char *)eax((Dword)frame.wall);
    selected_wall = ax(*(const volatile short *)(wall + 10));
}

void finish_lower_portal_pick(void)
{
    ecx(0);
    esi(1);
    selected_kind = read_cx();
    picking_state = read_si();
}
