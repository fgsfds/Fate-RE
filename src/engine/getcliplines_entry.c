/* Initialize the clip-line work list and select walls intersecting the search box.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SectorWord;
typedef struct {
    Dword z, y, x;
    unsigned char before_max_x[0x20];
    Dword max_x;
    Dword before_wall_end;
    Dword wall_end, sector_cursor, delta_y, delta_x;
    Dword min_y, min_x, max_y, mid_y, mid_x, radius, wall_delta_y;
    Dword before_endpoint;
    Dword end_y, end_x, wall_index, start_y, start_x;
    unsigned char before_arguments[0x18];
    Dword goal_y;
    SectorWord first_sector;
    Dword wall_distance;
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



extern volatile short clipnum, clipsectnum, clipsectorlist[];
extern const volatile unsigned short sqrtable[];
extern const volatile char sector[], wall[];

extern short from_bx(void), from_dx(void), from_cx(void);
extern unsigned char cl(unsigned char), from_cl(void);
#pragma aux from_bx = "" value [bx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];

int initialize_clip_line_count(void)
{
    volatile ClipLinesFrame frame;
    edx(0);
    ebx(frame.first_sector.value);
    clipnum = from_dx();
    return from_bx() < 0;
}

void clip_line_midpoint(void)
{
    volatile ClipLinesFrame frame;
    Dword x, y, endpoint_y, origin_x;
    x = eax(from_eax() + from_ecx());
    x = eax((long)x >> 1);
    endpoint_y = edx(frame.goal_y);
    frame.mid_x = x;
    y = eax(frame.y);
    origin_x = ebx(frame.x);
    y = eax(y + endpoint_y);
    ecx(from_ecx() - origin_x);
    y = eax((long)y >> 1);
    frame.delta_x = from_ecx();
    frame.mid_y = y;
}

void clip_line_squared_distance(void)
{
    volatile ClipLinesFrame frame;
    Dword x, y, origin;
    y = eax(from_edx());
    x = edx(frame.delta_x);
    x = edx(x * from_edx());
    origin = ecx(frame.y);
    y = eax(y - origin);
    frame.delta_y = y;
    y = eax(y * from_eax());
    eax(y + x);
}

#pragma aux load_clip_line_wall_distance value [ebp];
Dword load_clip_line_wall_distance(void)
{
    volatile ClipLinesFrame frame;
    return frame.wall_distance;
}

int clip_radius_needs_absolute(void)
{
    return (long)from_eax() < 0;
}

void clip_radius_absolute(void)
{
    eax(0UL - from_eax());
}

int clip_radius_table_needs_scaling(void)
{
    return (signed char)from_cl() >= 11;
}

void lookup_clip_radius(void)
{
    eax(sqrtable[from_eax()]);
}

void scale_clip_radius_index(void)
{
    cl(from_cl() - 9);
    cl(from_cl() & 0xfe);
    eax((long)from_eax() >> (from_cl() & 31));
}

void scale_clip_radius_result(void)
{
    cl((signed char)from_cl() >> 1);
    eax(from_eax() << (from_cl() & 31));
}

void set_clip_line_radius(void)
{
    volatile ClipLinesFrame frame;
    Dword value = eax((long)from_eax() >> 10);
    value = eax(value + 1024);
    value = eax(value + from_ebp());
    frame.radius = eax(value + 8);
}

void initialize_clip_search_box(void)
{
    volatile ClipLinesFrame frame;
    Dword coordinate, radius;
    coordinate = eax(frame.mid_x);
    radius = edx(frame.radius);
    frame.min_x = eax(coordinate - radius);
    coordinate = eax(frame.mid_y);
    frame.min_y = eax(coordinate - radius);
    coordinate = eax(frame.mid_x);
    coordinate = eax(coordinate + radius);
    edi(0);
    frame.max_x = coordinate;
    coordinate = eax(frame.mid_y);
    frame.sector_cursor = from_edi();
    coordinate = eax(coordinate + radius);
    ecx(1);
    frame.max_y = coordinate;
    eax(frame.first_sector.value);
    clipsectnum = from_cx();
    clipsectorlist[0] = from_ax();
}

#pragma aux load_clip_line_sector_cursor value [ebp];
Dword load_clip_line_sector_cursor(void)
{
    volatile ClipLinesFrame frame;
    return frame.sector_cursor;
}

int clip_line_has_wall_sector(void)
{
    Dword count = eax(clipsectnum);
    return (long)count > (long)from_ebp();
}

void select_clip_line_wall_range(void)
{
    volatile ClipLinesFrame frame;
    Dword index, offset, first, count;
    index = edx(clipsectorlist[from_ebp()]);
    offset = eax(index);
    offset = eax(offset << 2);
    offset = eax(offset + index);
    offset = eax(offset << 3);
    offset = eax(offset + (Dword)sector);
    first = edx(*(const volatile short *)offset);
    count = eax(*(const volatile short *)(offset + 2));
    ebx(first + count);
    esi((Dword)wall);
    frame.wall_index = first;
    edx(first << 5);
    frame.wall_end = from_ebx();
    esi(from_esi() + from_edx());
}

int load_clip_line_wall_endpoints(void)
{
    volatile ClipLinesFrame frame;
    const volatile Dword *from = (const volatile Dword *)from_esi();
    Dword to, x, y;
    to = eax(*(const volatile short *)((const volatile char *)from + 8));
    x = edx(from[0]);
    to = eax(to << 5);
    frame.start_x = x;
    y = edx(from[1]);
    to = eax(to + (Dword)wall);
    frame.start_y = y;
    x = edx(*(const volatile Dword *)to);
    y = eax(*(const volatile Dword *)(to + 4));
    edi(frame.min_x);
    frame.end_y = y;
    eax(frame.start_x);
    frame.end_x = x;
    return (long)from_eax() >= (long)from_edi();
}

int clip_wall_end_left_of_box(void)
{
    return (long)from_edx() < (long)from_edi();
}

int clip_wall_start_within_right_edge(void)
{
    volatile ClipLinesFrame frame;
    Dword x = eax(frame.start_x);
    Dword right = edx(frame.max_x);
    return (long)x <= (long)right;
}

int clip_wall_end_right_of_box(void)
{
    volatile ClipLinesFrame frame;
    return (long)from_edx() < (long)frame.end_x;
}

int clip_wall_start_within_top_edge(void)
{
    volatile ClipLinesFrame frame;
    Dword y = eax(frame.start_y);
    Dword top = ecx(frame.min_y);
    return (long)y >= (long)top;
}

int clip_wall_end_above_box(void)
{
    volatile ClipLinesFrame frame;
    return (long)from_ecx() > (long)frame.end_y;
}

#pragma aux load_clip_search_bottom value [ebp];
Dword load_clip_search_bottom(void)
{
    volatile ClipLinesFrame frame;
    eax(frame.start_y);
    return frame.max_y;
}

int clip_wall_start_within_bottom_edge(void)
{
    return (long)from_eax() <= (long)from_ebp();
}

int clip_wall_end_below_box(void)
{
    volatile ClipLinesFrame frame;
    return (long)from_ebp() < (long)frame.end_y;
}
