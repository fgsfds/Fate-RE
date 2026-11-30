/* Queue an adjacent sector and use its slope to refine the vertical range.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    short first_wall, wall_count;
    long ceiling_z, floor_z;
    short ceiling_flags, floor_flags;
    unsigned char remaining[24];
} RangeSector;
typedef struct {
    long x, y;
    short endpoint, opposite_wall, next_sector;
    unsigned char remaining[18];
} RangeWall;
typedef struct {
    Dword z, y, x;
    unsigned char before_samples[0x1c];
    long floor_sample, ceiling_sample;
    unsigned char before_y_cross[0xc];
    long y_cross, neighbor_offset;
    long cursor, wall_end;
    Dword min_x, max_x, max_y, min_y, delta_y;
    unsigned char before_wall_index[8];
    long wall_index, box_cross, wall_x, neighbor;
    long queue_index;
    unsigned char before_saved_count[4];
    Dword saved_count;
    unsigned char before_results[0x14];
    volatile long *ceiling, *ceiling_hit, *floor, *floor_hit;
    Dword distance;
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
#pragma aux range_frame = "" parm [edi] modify exact [];
extern void slope_frame(volatile ZRangeSlopeStack *);
#pragma aux slope_frame = "" parm [ebx] modify exact [];

extern Dword from_esi(void);
#pragma aux from_esi = "" value [esi] modify exact [];
extern short ax(short), bx(short), read_ax(void), read_bx(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
#pragma aux read_ax = "" value [ax] modify exact [];
#pragma aux read_bx = "" value [bx] modify exact [];
extern unsigned char bh(unsigned char), bl(unsigned char), read_bl(void);
#pragma aux bh = "" parm [bh] value [bh] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux read_bl = "" value [bl] modify exact [];

#define PARALLAX_RANGE_PLANE(name, field) \
int name(void) \
{ \
    const volatile RangeSector *neighbor = (const volatile RangeSector *)from_eax(); \
    bx(neighbor->field); \
    bh(0); \
    bl(read_bl() & 1); \
    return ebx(read_bx()) != 0; \
}
PARALLAX_RANGE_PLANE(range_neighbor_ceiling_parallax, ceiling_flags)
PARALLAX_RANGE_PLANE(range_neighbor_floor_parallax, floor_flags)

int below_neighbor_ceiling(void)
{
    volatile ZRangeFrame frame;
    const volatile RangeSector *s = (const volatile RangeSector *)from_eax();
    Dword limit, z;
    range_frame(&frame);
    limit = ebx(s->ceiling_z);
    frame.neighbor_offset = ebx(limit + 768);
    z = ebx(frame.z);
    return (long)z > frame.neighbor_offset;
}

int above_neighbor_floor(void)
{
    volatile ZRangeFrame frame;
    const volatile RangeSector *s = (const volatile RangeSector *)from_eax();
    Dword limit, z;
    range_frame(&frame);
    limit = eax(s->floor_z);
    z = ebx(frame.z);
    limit = eax(limit - 768);
    return (long)limit > (long)z;
}

void start_range_queue_lookup(void)
{
    volatile ZRangeFrame frame;
    Dword index;
    range_frame(&frame);
    index = eax(range_clip_count);
    index = eax(index - 1);
    ebx(frame.neighbor);
    frame.queue_index = index;
}

int range_queue_has_neighbor(void)
{
    Dword index = from_eax();
    Dword queued = eax(range_clip_sectors[index]);
    return queued == from_ebx();
}

void previous_range_queue_entry(void)
{
    volatile ZRangeFrame frame;
    range_frame(&frame);
    --frame.queue_index;
}

int range_queue_lookup_active(void)
{
    volatile ZRangeFrame frame;
    range_frame(&frame);
    return (long)eax(frame.queue_index) >= 0;
}

int range_queue_neighbor_found(void)
{
    volatile ZRangeFrame frame;
    range_frame(&frame);
    return frame.queue_index >= 0;
}

void append_range_neighbor(void)
{
    volatile ZRangeFrame frame;
    Dword index, neighbor;
    short low;
    range_frame(&frame);
    low = ax(range_clip_count);
    frame.saved_count = from_eax();
    index = eax(low);
    neighbor = ebx(frame.neighbor);
    range_clip_sectors[index] = bx(neighbor);
    index = eax(frame.saved_count);
    index = eax(index + 1);
    range_clip_count = ax(index);
}

extern void range_frame_x(volatile ZRangeFrame *);
#pragma aux range_frame_x = "" parm [edx] modify exact [];

#define INNER_RANGE_X(name, edge, adjustment, relation) \
int name(void) \
{ \
    volatile ZRangeFrame frame; \
    Dword limit, x, other = from_edi(); \
    range_frame_x(&frame); \
    limit = eax(frame.edge); \
    x = ebx(frame.wall_x); \
    limit = eax(limit adjustment 1024UL); \
    return (long)limit relation (long)x || (long)limit relation (long)other; \
}
INNER_RANGE_X(range_crosses_inner_left, min_x, +, <=)
INNER_RANGE_X(range_crosses_inner_right, max_x, -, >=)

#define INNER_RANGE_Y(name, edge, adjustment, relation) \
int name(void) \
{ \
    volatile ZRangeFrame frame; \
    Dword limit, y = from_ecx(), other = from_esi(); \
    range_frame(&frame); \
    limit = eax(frame.edge); \
    limit = eax(limit adjustment 1024UL); \
    return (long)y relation (long)limit || (long)other relation (long)limit; \
}
INNER_RANGE_Y(range_crosses_inner_top, min_y, +, >=)
INNER_RANGE_Y(range_crosses_inner_bottom, max_y, -, <=)

void expand_range_y_cross(void)
{
    volatile ZRangeFrame frame;
    Dword span;
    range_frame(&frame);
    span = eax(from_edx() << 10);
    if ((long)from_edx() > 0)
        frame.y_cross += span;
    else
        frame.y_cross -= span;
}

void contract_range_x_cross(void)
{
    volatile ZRangeFrame frame;
    Dword span, delta;
    range_frame(&frame);
    span = eax(frame.delta_y);
    delta = edi(frame.delta_y);
    span = eax(span << 10);
    if ((long)delta > 0)
        frame.box_cross -= span;
    else
        frame.box_cross += span;
}

int range_inner_edges_intersect(void)
{
    volatile ZRangeFrame frame;
    Dword y_cross;
    range_frame(&frame);
    y_cross = eax(frame.y_cross);
    return (long)y_cross < frame.box_cross;
}

extern void getzsofslope(long, long, long, volatile long *, volatile long *);
void get_range_neighbor_slope(void)
{
    volatile ZRangeFrame frame;
    volatile long *ceiling, *floor;
    Dword x, y;
    range_frame(&frame);
    floor = (volatile long *)eax((Dword)&frame.floor_sample);
    ceiling = (volatile long *)ecx((Dword)&frame.ceiling_sample);
    y = ebx(frame.y);
    x = edx(frame.x);
    getzsofslope((short)frame.neighbor, x, y, ceiling, floor);
}

#define IMPROVE_RANGE_PLANE(name, plane, relation) \
void name(void) \
{ \
    volatile ZRangeFrame frame; \
    volatile long *bound, *hit; \
    Dword z, sector_id; \
    range_frame(&frame); \
    bound = (volatile long *)edx((Dword)frame.plane); \
    z = eax(frame.plane##_sample); \
    if ((long)z relation *bound) { \
        *bound = z; \
        sector_id = eax(frame.neighbor); \
        hit = (volatile long *)edx((Dword)frame.plane##_hit); \
        *hit = eax(sector_id + 16384UL); \
    } \
}
IMPROVE_RANGE_PLANE(improve_range_ceiling, ceiling, >)
IMPROVE_RANGE_PLANE(improve_range_floor, floor, <)

#pragma aux advance_range_wall_address value [ebp];
Dword advance_range_wall_address(void)
{
    return from_ebp() + 32UL;
}

void advance_range_wall_index(void)
{
    volatile ZRangeFrame frame;
    Dword index;
    range_frame(&frame);
    index = eax(frame.wall_index);
    frame.wall_index = eax(index + 1);
}

int has_range_wall(void)
{
    volatile ZRangeFrame frame;
    Dword index;
    range_frame(&frame);
    index = eax(frame.wall_index);
    return (long)index < frame.wall_end;
}

int advance_range_sector(void)
{
    volatile ZRangeFrame frame;
    Dword cursor, count;
    range_frame(&frame);
    cursor = ebx(frame.cursor);
    cursor = ebx(cursor + 1);
    count = eax(range_clip_count);
    frame.cursor = cursor;
    return (long)count > (long)cursor;
}

int range_other_x_reaches_edge(void)
{
    return (long)from_edi() >= (long)from_eax();
}
