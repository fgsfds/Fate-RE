/* Reject walls outside the getzrange search box and clip mode.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    short first_wall, wall_count;
    unsigned char remaining[36];
} RangeSector;
typedef struct {
    long x, y;
    short endpoint, opposite_wall, next_sector;
    unsigned char remaining[18];
} RangeWall;
typedef struct {
    Dword z, y, x;
    unsigned char before_y_cross[0x30];
    long y_cross, neighbor_offset;
    long cursor, wall_end;
    Dword min_x, max_x, max_y, min_y, delta_y;
    unsigned char before_wall_index[8];
    long wall_index, box_cross, wall_x, neighbor;
    Dword margin;
    unsigned char before_results[0x1c];
    volatile long *ceiling, *ceiling_hit, *floor, *floor_hit;
    Dword distance;
    unsigned char clip_mode;
} ZRangeFrame;
typedef struct {
    volatile long *floor_arg;
    ZRangeFrame range;
} ZRangeSlopeStack;

extern volatile short range_clip_sectors[], range_clip_count;
extern const volatile RangeSector range_sectors[];
extern const volatile RangeWall range_walls[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_edx(void), from_ecx(void), from_ebx(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern short sector_in_cx(void), sector_in_si(void), word_in_dx(short);
#pragma aux sector_in_cx = "" value [cx] modify exact [];
#pragma aux sector_in_si = "" value [si] modify exact [];
#pragma aux word_in_dx = "" parm [dx] value [dx] modify exact [];
extern void range_frame(volatile ZRangeFrame *);
#pragma aux range_frame = "" parm [edx] modify exact [];
extern void slope_frame(volatile ZRangeSlopeStack *);
#pragma aux slope_frame = "" parm [ebx] modify exact [];

extern Dword from_esi(void);
#pragma aux from_esi = "" value [esi] modify exact [];
extern short ax(short), bx(short), read_ax(void), read_bx(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
#pragma aux read_ax = "" value [ax] modify exact [];
#pragma aux read_bx = "" value [bx] modify exact [];
extern unsigned char al(unsigned char), ah(unsigned char), read_al(void);
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux read_al = "" value [al] modify exact [];
extern const volatile short range_editor_mode;

void load_range_wall_endpoint(void)
{
    const volatile RangeWall *wall = (const volatile RangeWall *)from_ebp();
    Dword index = eax(wall->endpoint);
    Dword base = esi((Dword)range_walls);
    index = eax(index * 32UL);
    esi(base + index);
}

int range_wall_intersects_left(void)
{
    volatile ZRangeFrame frame;
    const volatile RangeWall *first, *second;
    Dword limit, x1, x2;
    range_frame(&frame);
    limit = edx(frame.min_x);
    first = (const volatile RangeWall *)from_ebp();
    second = (const volatile RangeWall *)from_esi();
    x1 = eax(first->x);
    x2 = edi(second->x);
    frame.wall_x = x1;
    return (long)x1 >= (long)limit || (long)x2 >= (long)limit;
}

int range_wall_intersects_right(void)
{
    volatile ZRangeFrame frame;
    Dword limit, x1, x2 = from_edi();
    range_frame(&frame);
    x1 = eax(frame.wall_x);
    limit = ecx(frame.max_x);
    return (long)x1 <= (long)limit || (long)x2 <= (long)limit;
}

int range_wall_intersects_top(void)
{
    volatile ZRangeFrame frame;
    const volatile RangeWall *first, *second;
    Dword limit, y1, y2;
    range_frame(&frame);
    limit = edx(frame.min_y);
    first = (const volatile RangeWall *)from_ebp();
    second = (const volatile RangeWall *)from_esi();
    y1 = ecx(first->y);
    y2 = esi(second->y);
    return (long)y1 >= (long)limit || (long)y2 >= (long)limit;
}

int range_wall_intersects_bottom(void)
{
    volatile ZRangeFrame frame;
    Dword limit, y1 = from_ecx(), y2 = from_esi();
    range_frame(&frame);
    limit = eax(frame.max_y);
    return (long)y1 <= (long)limit || (long)y2 <= (long)limit;
}

int range_wall_faces_position(void)
{
    volatile ZRangeFrame frame;
    Dword x, y, dx, dy;
    range_frame(&frame);
    x = ebx(frame.wall_x);
    dx = edx(from_edi());
    dy = eax(from_esi());
    dx = edx(dx - x);
    x = ebx(frame.x);
    dy = eax(dy - from_ecx());
    x = ebx(x - frame.wall_x);
    frame.delta_y = dy;
    x = ebx(x * frame.delta_y);
    y = eax(frame.y);
    y = eax(y - from_ecx());
    y = eax(y * dx);
    return (long)y >= (long)x;
}

Dword choose_range_y_edge(void)
{
    volatile ZRangeFrame frame;
    range_frame(&frame);
    if ((long)from_edx() > 0)
        return frame.min_y;
    return frame.max_y;
}

void project_range_y_edge(void)
{
    volatile ZRangeFrame frame;
    Dword limit, dx;
    range_frame(&frame);
    dx = ebx(from_edx());
    limit = eax(from_eax() - from_ecx());
    frame.y_cross = ebx(dx * limit);
}

Dword choose_range_x_edge(void)
{
    volatile ZRangeFrame frame;
    range_frame(&frame);
    if ((long)frame.delta_y > 0)
        return frame.max_x;
    return frame.min_x;
}

int compare_projected_range_edges(void)
{
    volatile ZRangeFrame frame;
    Dword limit, dy;
    range_frame(&frame);
    limit = eax(from_eax() - frame.wall_x);
    dy = ebx(frame.delta_y);
    frame.box_cross = ebx(dy * limit);
    limit = eax(frame.y_cross);
    return (long)limit < frame.box_cross;
}

int range_uses_default_wall_clip(void)
{
    volatile ZRangeFrame frame;
    range_frame(&frame);
    return frame.clip_mode == 0;
}

int range_uses_projectile_clip(void)
{
    volatile ZRangeFrame frame;
    range_frame(&frame);
    eax(0);
    al(frame.clip_mode);
    return from_eax() == 1;
}

#define RANGE_WALL_FLAG(name, flag) \
int name(void) \
{ \
    const volatile unsigned char *wall = (const volatile unsigned char *)from_ebp(); \
    ax(*(const volatile short *)(wall + 14)); \
    ah(0); \
    al(read_al() & flag); \
    return eax(read_ax()) != 0; \
}
RANGE_WALL_FLAG(range_wall_player_blocking, 1)
RANGE_WALL_FLAG(range_wall_projectile_blocking, 64)

int load_range_neighbor_sector(void)
{
    volatile ZRangeFrame frame;
    Dword index, copy;
    range_frame(&frame);
    index = eax(frame.neighbor);
    frame.neighbor_offset = index;
    copy = ebx(frame.neighbor_offset);
    index = eax(index * 4UL);
    index = eax(index + copy);
    index = eax(index * 8UL);
    bx(range_editor_mode);
    eax(index + (Dword)range_sectors);
    return read_bx() != 0;
}
