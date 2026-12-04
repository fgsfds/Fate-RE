/* Emit the five wall clip lines or enqueue its traversable neighbor.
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
    Dword wall_y_offset, wall_x_offset, before_max_x;
    Dword max_x;
    Dword wall_hit_tag;
    Dword wall_end, sector_cursor, delta_y, delta_x;
    Dword min_y, min_x, max_y, mid_y, mid_x, radius, wall_delta_y;
    Dword before_endpoint;
    Dword end_y, end_x;
    SectorWord wall_index;
    Dword start_y, start_x, pending_sector;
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






extern volatile short clipsectnum, clipsectorlist[];
extern Dword from_edx(void);
extern short dx(short), from_dx(void), cx(short), from_cx(void);
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];

extern void addclipline(Dword x0, Dword y0, Dword x1, Dword y1, long hit_tag);
#pragma aux addclipline parm [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

int clip_vertical_edge_orientation(void)
{
    volatile ClipLinesFrame frame;
    Dword direction = eax(frame.delta_x);
    edi(frame.wall_distance);
    return (long)direction >= 0;
}

void invert_clip_edge_offset(void)
{
    edi(0UL - from_edi());
}

void add_clip_vertical_start(void)
{
    volatile ClipLinesFrame frame;
    Dword tag = eax(frame.wall_index.words.low);
    Dword y1 = ecx(frame.start_y);
    Dword y0, x0;
    tag = eax(tag + 0x8000);
    y0 = edx(frame.start_y);
    frame.wall_hit_tag = tag;
    x0 = eax(frame.start_x);
    y1 = ecx(y1 + from_edi());
    x0 = eax(x0 - from_edi());
    y0 = edx(y0 - from_edi());
    addclipline(x0, y0, x0, y1, tag);
}


int clip_horizontal_edge_orientation(void)
{
    volatile ClipLinesFrame frame;
    Dword direction = ecx(frame.delta_y);
    edi(frame.wall_distance);
    return (long)direction >= 0;
}

void add_clip_horizontal_start(void)
{
    volatile ClipLinesFrame frame;
    Dword tag = eax(frame.wall_index.words.low);
    Dword y0 = edx(frame.start_y);
    Dword x1 = ebx(frame.start_x);
    Dword x0;
    tag = eax(tag + 0x8000);
    y0 = edx(y0 - from_edi());
    x1 = ebx(x1 - from_edi());
    frame.wall_hit_tag = tag;
    x0 = eax(frame.start_x);
    ecx(y0);
    x0 = eax(x0 + from_edi());
    addclipline(x0, y0, x1, y0, tag);
}


int choose_clip_x_offset_sign(void)
{
    volatile ClipLinesFrame frame;
    Dword distance = eax(frame.wall_distance);
    Dword dy = ebx(frame.wall_delta_y);
    frame.wall_x_offset = distance;
    return (long)dy > 0;
}

void negate_clip_x_offset(void)
{
    volatile ClipLinesFrame frame;
    Dword distance = ecx(from_eax());
    frame.wall_x_offset = ecx(0UL - distance);
}

int choose_clip_y_offset_sign(void)
{
    volatile ClipLinesFrame frame;
    frame.wall_y_offset = eax(frame.wall_distance);
    return (long)from_ebp() >= 0;
}

void negate_clip_y_offset(void)
{
    volatile ClipLinesFrame frame;
    Dword distance = edi(from_eax());
    frame.wall_y_offset = edi(0UL - distance);
}


void start_clip_neighbor_lookup(void)
{
    volatile ClipLinesFrame frame;
    Dword count = eax(clipsectnum);
    frame.pending_sector = eax(count - 1);
}

int clip_neighbor_already_queued(void)
{
    const volatile short *wall = (const volatile short *)from_esi();
    short neighbor = cx(wall[6]);
    return neighbor == clipsectorlist[from_eax()];
}

void previous_clip_neighbor_candidate(void)
{
    volatile ClipLinesFrame frame;
    frame.pending_sector = edx(from_eax() - 1);
}

int clip_neighbor_lookup_continues(void)
{
    volatile ClipLinesFrame frame;
    return (long)eax(frame.pending_sector) >= 0;
}

int clip_neighbor_lookup_found(void)
{
    volatile ClipLinesFrame frame;
    return (long)frame.pending_sector >= 0;
}

void push_clip_neighbor(void)
{
    const volatile short *wall = (const volatile short *)from_esi();
    short count = dx(clipsectnum);
    Dword index = eax(count);
    edx(from_edx() + 1);
    clipsectnum = from_dx();
    dx(wall[6]);
    clipsectorlist[index] = from_dx();
}

void advance_clip_wall_index(void)
{
    volatile ClipLinesFrame frame;
    Dword index = ecx(frame.wall_index.value);
    index = ecx(index + 1);
    esi(from_esi() + 32);
    frame.wall_index.value = index;
}

int clip_sector_has_more_walls(void)
{
    volatile ClipLinesFrame frame;
    Dword index = eax(frame.wall_index.value);
    return (long)index < (long)frame.wall_end;
}

void advance_clip_wall_sector(void)
{
    volatile ClipLinesFrame frame;
    ++frame.sector_cursor;
}

/* Views of the caller's frame after the line's hit tag is on the stack. */
typedef struct {
    Dword pushed_tag;
    ClipLinesFrame frame;
} ClipLineArgumentFrame;

void stage_vertical_start_x(void)
{
    volatile ClipLineArgumentFrame args;
    eax(args.frame.start_x);
}

void stage_vertical_end_arguments(void)
{
    volatile ClipLinesFrame frame;
    ebx(frame.wall_hit_tag);
    ecx(frame.end_y);
    eax(frame.end_x);
    edx(frame.end_y);
}


void stage_horizontal_start_x(void)
{
    volatile ClipLineArgumentFrame args;
    eax(args.frame.start_x);
    ecx(from_edx());
    eax(from_eax() + from_edi());
}

void stage_horizontal_end_arguments(void)
{
    volatile ClipLinesFrame frame;
    edx(frame.wall_hit_tag);
    ebx(frame.end_x);
    eax(frame.end_x);
}

void stage_horizontal_end_y(void)
{
    volatile ClipLineArgumentFrame args;
    edx(args.frame.end_y);
    ebx(from_ebx() - from_edi());
    edx(from_edx() - from_edi());
    eax(from_eax() + from_edi());
    ecx(from_edx());
}

void push_line_tag_from_eax(void)
{
    addclipline(from_eax(), from_edx(), from_ebx(), from_ecx(), from_eax());
}

void push_line_tag_from_ebx(void)
{
    addclipline(from_eax(), from_edx(), from_ebx(), from_ecx(), from_ebx());
}

void push_line_tag_from_edx(void)
{
    addclipline(from_eax(), from_edx(), from_ebx(), from_ecx(), from_edx());
}

void stage_offset_line_tag_and_end_y(void)
{
    volatile ClipLinesFrame frame;
    eax(frame.wall_index.words.low);
    ecx(frame.end_y);
}

#pragma aux stage_offset_line_y_shift value [ebp];
Dword stage_offset_line_y_shift(void)
{
    volatile ClipLinesFrame frame;
    return frame.wall_y_offset;
}

void stage_offset_line_prefix(void)
{
    volatile ClipLinesFrame frame;
    ebx(frame.end_x);
    edx(frame.start_y);
    eax(from_eax() + 0x8000);
    ecx(from_ecx() + from_ebp());
    edx(from_edx() + from_ebp());
}

void stage_offset_line_x_shift(void)
{
    volatile ClipLineArgumentFrame args;
    eax(args.frame.wall_x_offset);
}

#pragma aux stage_offset_line_saved_x_shift value [ebp];
Dword stage_offset_line_saved_x_shift(void)
{
    volatile ClipLineArgumentFrame args;
    return args.frame.wall_x_offset;
}

void offset_clip_line_x_coordinates(void)
{
    volatile ClipLineArgumentFrame args;
    ebx(from_ebx() + from_eax());
    eax(args.frame.start_x);
    eax(from_eax() + from_ebp());
}
