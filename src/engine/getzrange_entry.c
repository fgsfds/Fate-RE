/* Initialize the nearest ceiling and floor search and its wall traversal.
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
    unsigned char before_cursor[0x38];
    long cursor, wall_end;
    Dword min_x, max_x, max_y, min_y, delta_y;
    unsigned char before_wall_index[8];
    long wall_index, box_cross, wall_x, neighbor;
    Dword margin;
    unsigned char before_results[0x1c];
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

int range_has_sector(void)
{
    esi(from_ecx());
    return sector_in_cx() >= 0;
}

void initialize_missing_range(void)
{
    volatile ZRangeFrame frame;
    range_frame(&frame);
    *(volatile long *)eax((Dword)frame.ceiling) = (-2147483647L - 1);
    *(volatile long *)eax((Dword)frame.ceiling_hit) = -1;
    *(volatile long *)eax((Dword)frame.floor) = 2147483647L;
    *(volatile long *)eax((Dword)frame.floor_hit) = -1;
}

void prepare_range_left_x(void)
{
    volatile ZRangeFrame frame;
    Dword margin, x;
    range_frame(&frame);
    margin = eax(frame.distance);
    margin = eax(margin + 1025UL);
    frame.margin = margin;
    x = eax(frame.x);
    margin = edx(frame.margin);
    frame.min_x = eax(x - margin);
    eax(frame.y);
}

#pragma aux prepare_range_floor_output value [ebp];
volatile long *prepare_range_floor_output(void)
{
    volatile ZRangeFrame frame;
    range_frame(&frame);
    return frame.floor;
}

void prepare_range_bounds(void)
{
    volatile ZRangeFrame frame;
    Dword y, margin, x;
    range_frame(&frame);
    y = eax(from_eax() - from_edx());
    ebx(frame.y);
    frame.min_y = y;
    x = eax(frame.x);
    edi(sector_in_cx());
    x = eax(x + from_edx());
    ecx((Dword)frame.ceiling);
    frame.max_x = x;
    eax(frame.y);
}

void prepare_range_y_after_floor_arg(void)
{
    volatile ZRangeSlopeStack stack;
    Dword y;
    slope_frame(&stack);
    y = eax(from_eax() + from_edx());
    edx(stack.range.x);
    stack.range.max_y = y;
}

extern void getzsofslope(long, long, long, volatile long *, volatile long *);
void query_initial_slope(void)
{
    getzsofslope(from_edi(), from_edx(), from_ebx(), (volatile long *)from_ecx(), (volatile long *)from_ebp());
}

void record_initial_range_result(void)
{
    volatile ZRangeFrame frame;
    volatile long *ceiling_hit, *floor_hit;
    Dword hit, one, cursor;
    range_frame(&frame);
    ceiling_hit = (volatile long *)eax((Dword)frame.ceiling_hit);
    hit = edi(from_edi() + 16384UL);
    floor_hit = (volatile long *)edx((Dword)frame.floor_hit);
    *ceiling_hit = hit;
    eax(hit);
    *floor_hit = hit;
    one = edx(1);
    /* Both hit IDs agree, which initializes the queue cursor to zero. */
    cursor = eax(from_eax() ^ from_edi());
    range_clip_sectors[0] = sector_in_si();
    frame.cursor = cursor;
    range_clip_count = word_in_dx(one);
}

void load_range_sector_walls(void)
{
    volatile ZRangeFrame frame;
    Dword index, sector_id, offset, first, count, end;
    const volatile RangeSector *sector;
    range_frame(&frame);
    index = eax(frame.cursor);
    sector_id = edx(range_clip_sectors[index]);
    offset = eax(sector_id);
    offset = eax(offset * 4UL);
    offset = eax(offset + sector_id);
    offset = eax(offset * 8UL);
    sector = (const volatile RangeSector *)eax((Dword)range_sectors + offset);
    first = edx(sector->first_wall);
    count = eax(sector->wall_count);
    end = ebx(first + count);
    frame.wall_index = first;
    edx(first * 32UL);
    frame.wall_end = end;
}

#pragma aux current_range_wall value [ebp];
const volatile RangeWall *current_range_wall(void)
{
    return (const volatile RangeWall *)((const volatile unsigned char *)range_walls + from_edx());
}

int range_neighbor_exists(void)
{
    volatile ZRangeFrame frame;
    const volatile RangeWall *wall = (const volatile RangeWall *)from_ebp();
    Dword neighbor;
    range_frame(&frame);
    neighbor = eax(wall->next_sector);
    frame.neighbor = neighbor;
    return (long)neighbor >= 0;
}
