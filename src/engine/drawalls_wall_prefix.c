/* Initialize a visible wall scan and pick its wall at the editor cursor.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_neighbor[12];
    short next_sector;
    unsigned char trailing[18];
} Wall;
typedef struct {
    unsigned char bytes[40];
} Sector;
typedef struct {
    long bunch;
    unsigned char before_mask_count[12];
    long mask_count, occluders, clipped_count, sector, neighbor;
    unsigned char before_wall_id[4];
    long wall_id;
    const volatile Sector *neighbor_sector;
    long left;
    unsigned char before_wall[8];
    const volatile Wall *wall;
    long scan;
} WallFrame;

extern const volatile Wall walls[];
extern const volatile Sector sectors[];
extern const volatile short bunchfirst[], scan_wall[], upper_plane_edge[], lower_clip_edge[];
extern const volatile short upper_clip_edge[], lower_plane_edge[], initial_mask_count;
extern const volatile long left_bound[], right_bound[], occluder_count, picking_x, picking_y;
extern volatile short picking_state, selected_sector, selected_wall, selected_kind;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_esi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern short in_ax(short), in_bx(short), in_cx(short), in_dx(short), in_si(short), in_di(short);
#pragma aux in_ax = "" parm [ax] value [ax] modify exact [];
#pragma aux in_bx = "" parm [bx] value [bx] modify exact [];
#pragma aux in_cx = "" parm [cx] value [cx] modify exact [];
#pragma aux in_dx = "" parm [dx] value [dx] modify exact [];
#pragma aux in_si = "" parm [si] value [si] modify exact [];
#pragma aux in_di = "" parm [di] value [di] modify exact [];
extern short read_ax(void), read_bx(void), read_cx(void), read_si(void), read_di(void);
#pragma aux read_ax = "" value [ax] modify exact [];
#pragma aux read_bx = "" value [bx] modify exact [];
#pragma aux read_cx = "" value [cx] modify exact [];
#pragma aux read_si = "" value [si] modify exact [];
#pragma aux read_di = "" value [di] modify exact [];
extern void wall_frame(volatile WallFrame *);
#pragma aux wall_frame = "" parm [edi] modify exact [];

void find_first_wall_scan(void)
{
    volatile WallFrame frame;
    long bunch;
    wall_frame(&frame);
    bunch = eax(frame.bunch);
    eax(bunchfirst[bunch]);
}

#pragma aux read_wall_right value [ebp];
long read_wall_right(void)
{
    return right_bound[from_ebx()];
}

int wall_right_is_visible(void)
{
    volatile WallFrame frame;
    long left, right;
    short top, bottom;
    wall_frame(&frame);
    left = eax(left_bound[from_ebx()]);
    right = from_ebp();
    top = in_dx(upper_plane_edge[right]);
    bottom = in_si(lower_clip_edge[right]);
    frame.left = left;
    return top < bottom;
}

void start_wall_clip_search(void)
{
    esi(from_eax());
}

int wall_clip_column_is_visible(void)
{
    Dword column = from_esi();
    short top = in_ax(upper_plane_edge[column]);
    return top < lower_clip_edge[column];
}

int wall_clip_search_before_right(void)
{
    return (long)from_esi() < (long)from_ebp();
}

int prepare_wall_neighbor(void)
{
    volatile WallFrame frame;
    Dword index, wall_offset, sector_offset, count, initial, state, clear;
    const volatile Wall *wall;
    const volatile Sector *neighbor;
    wall_frame(&frame);
    index = eax(frame.scan);
    index = eax(scan_wall[index]);
    wall = (const volatile Wall *)edx((Dword)walls);
    frame.wall_id = index;
    wall_offset = eax(index * 32UL);
    wall = (const volatile Wall *)edx((Dword)wall + wall_offset);
    index = eax(wall->next_sector);
    frame.wall = wall;
    frame.neighbor = index;
    sector_offset = edx(index);
    index = eax(index * 4UL);
    index = eax(index + sector_offset);
    neighbor = (const volatile Sector *)edx((Dword)sectors);
    index = eax(index * 8UL);
    neighbor = (const volatile Sector *)edx((Dword)neighbor + index);
    count = eax(occluder_count);
    clear = ecx(0);
    frame.occluders = count;
    initial = eax(initial_mask_count);
    frame.clipped_count = clear;
    frame.mask_count = initial;
    state = eax(picking_state);
    frame.neighbor_sector = neighbor;
    return state == 2;
}

int cursor_after_wall_start(void)
{
    volatile WallFrame frame;
    Dword x, left;
    wall_frame(&frame);
    left = esi(frame.left);
    x = eax(picking_x);
    return (long)x >= (long)left;
}

int cursor_before_wall_end(void)
{
    return (long)from_ebp() >= (long)from_eax();
}

int cursor_above_wall_opening(void)
{
    Dword x = eax(from_eax() * 2UL);
    Dword y = ebx(picking_y);
    Dword top = edx(*(const volatile short *)((const volatile unsigned char *)upper_clip_edge + x));
    return (long)top >= (long)y;
}

int cursor_below_wall_opening(void)
{
    Dword x = from_eax();
    Dword bottom = eax(*(const volatile short *)((const volatile unsigned char *)lower_plane_edge + x));
    return (long)bottom <= (long)from_ebx();
}

void pick_upper_wall(void)
{
    volatile WallFrame frame;
    Dword sector, wall;
    wall_frame(&frame);
    sector = eax(frame.sector);
    selected_sector = in_ax(sector);
    wall = eax(frame.wall_id);
    selected_wall = in_ax(wall);
    eax(1);
    selected_kind = read_ax();
    picking_state = read_ax();
}

void pick_lower_wall(void)
{
    volatile WallFrame frame;
    Dword sector, wall;
    wall_frame(&frame);
    sector = eax(frame.sector);
    esi(2);
    edi(1);
    selected_sector = in_ax(sector);
    selected_kind = read_si();
    wall = eax(frame.wall_id);
    picking_state = read_di();
    selected_wall = in_ax(wall);
}

int wall_has_neighbor(void)
{
    volatile WallFrame frame;
    wall_frame(&frame);
    return frame.neighbor >= 0;
}

void pick_solid_wall(void)
{
    volatile WallFrame frame;
    Dword sector, wall;
    wall_frame(&frame);
    sector = eax(frame.sector);
    ecx(1);
    ebx(0);
    selected_sector = in_ax(sector);
    selected_kind = read_bx();
    wall = eax(frame.wall_id);
    picking_state = read_cx();
    selected_wall = in_ax(wall);
}
