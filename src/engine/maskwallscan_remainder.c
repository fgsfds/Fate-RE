/* Clip and draw leftover masked-wall columns, then advance the planar mask. */
typedef unsigned long Dword;
typedef struct {
    long top;
    unsigned char before_bottom[12];
    long bottom;
    unsigned char before_first[12];
    long first;
    unsigned char before_palette[8];
    const unsigned char *palette;
    unsigned char before_upper[12];
    const volatile short *upper, *lower;
    long step;
    Dword destination;
    unsigned char before_column[4];
    long column, width;
    unsigned char lane, before_last_lane[3], last_lane, trailing[7];
    unsigned char saved_registers_and_return[16];
    const volatile long *depth, *texture_x;
} MaskWallFrame;

extern const volatile long windowx1, windowy1, globvis, globalshade, globalxpanning, globalzd;
extern const volatile short startumost[], startdmost[], globalpicnum;
extern const unsigned char *const volatile waloff[];
extern const volatile Dword row_offset[];
extern volatile Dword raster_texture_offset, raster_increment, raster_position;
extern const unsigned char *volatile raster_palette;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_esi(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern unsigned char in_al(unsigned char), in_cl(unsigned char), from_cl(void);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux in_cl = "" parm [cl] value [cl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];
extern void frame_in_ebx(volatile MaskWallFrame *);
#pragma aux frame_in_ebx = "" parm [ebx] modify exact [];

#pragma aux read_final_viewport_top parm [eax];
void read_final_viewport_top(long column)
{
    Dword index;
    index = eax((Dword)column + windowx1);
    edx(startumost[index]);
}

#pragma aux read_final_upper_rows value [ebp];
const volatile short *read_final_upper_rows(void)
{
    volatile MaskWallFrame frame;
    frame_in_ebx(&frame);
    return frame.upper;
}

#pragma aux stage_final_viewport_bottom parm [eax];
void stage_final_viewport_bottom(long top)
{
    volatile MaskWallFrame frame;
    Dword origin, x;
    frame_in_ebx(&frame);
    origin = edx(windowx1);
    frame.top = top;
    x = eax(frame.column);
    x = eax(x + origin);
    edx(startdmost[x]);
}

int compare_final_lower_rows(void)
{
    volatile MaskWallFrame frame;
    Dword x, rows, origin, relative;
    frame_in_ebx(&frame);
    x = eax(frame.column);
    rows = ecx((Dword)frame.lower);
    x = eax(x * 2);
    origin = ebx(windowy1);
    x = eax(x + rows);
    relative = edx(from_edx() - origin);
    return (long)eax(*(const volatile short *)x) < (long)relative;
}

#pragma aux publish_final_clip parm [eax];
int publish_final_clip(long bottom)
{
    volatile MaskWallFrame frame;
    long top;
    frame_in_ebx(&frame);
    top = esi(frame.top);
    frame.bottom = bottom;
    return bottom <= top;
}

void read_final_depth_and_shade(void)
{
    volatile MaskWallFrame frame;
    Dword column;
    const volatile long *depth;
    frame_in_ebx(&frame);
    column = ecx(frame.column);
    depth = (const volatile long *)eax((Dword)frame.depth);
    ebx(globvis);
    eax(depth[column]);
    esi(globalshade);
}

extern long getpalookup(long, long);
#pragma aux getpalookup parm [eax] [edx] value [eax] modify exact [eax];
#pragma aux lookup_final_shade parm [eax];
long lookup_final_shade(long visibility)
{
    return getpalookup(visibility, from_esi());
}

void publish_final_palette(void)
{
    volatile MaskWallFrame frame;
    frame_in_ebx(&frame);
    eax((Dword)frame.texture_x);
    raster_palette = (const unsigned char *)from_edx();
}

Dword read_final_texture_column(void)
{
    Dword column, pan;
    const volatile long *texture_x;
    pan = edi(globalxpanning);
    texture_x = (const volatile long *)from_eax();
    column = eax(texture_x[from_ecx()]);
    return column + pan;
}

#pragma aux read_remainder_texture_width value [ebp];
long read_remainder_texture_width(void)
{
    volatile MaskWallFrame frame;
    frame_in_ebx(&frame);
    return frame.width;
}

#pragma aux publish_final_texture_column parm [eax];
int publish_final_texture_column(long x)
{
    raster_texture_offset = x;
    return x < (long)from_ebp();
}

Dword read_final_texture_offset(void)
{
    return raster_texture_offset;
}

void mask_final_texture_column(void)
{
    raster_texture_offset &= from_ebp();
}

void prepare_final_vertical_position(void)
{
    volatile MaskWallFrame frame;
    Dword row, step;
    frame_in_ebx(&frame);
    row = eax(frame.top);
    row = eax(row - from_ebx());
    step = edx(raster_increment);
    row = eax(row + 1);
    edx(step * row);
    edi(frame.destination);
}

#pragma aux retain_final_first_row value [ebp];
long retain_final_first_row(void)
{
    volatile MaskWallFrame frame;
    frame_in_ebx(&frame);
    return frame.top;
}

void publish_final_raster_position(void)
{
    Dword z, tile;
    z = eax(globalzd);
    tile = ebx(globalpicnum);
    z = eax(z + from_edx());
    esi((Dword)waloff[tile]);
    raster_position = z;
}

extern void mvlineasm1(Dword, Dword, Dword, Dword, Dword, Dword);
#pragma aux mvlineasm1 parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
void draw_final_masked_column(void)
{
    volatile MaskWallFrame frame;
    Dword y, palette, position, stride, texture, screen, count, inc;
    frame_in_ebx(&frame);
    y = eax(frame.top);
    palette = ebx((Dword)raster_palette);
    position = edx(raster_position);
    stride = ecx(row_offset[y]);
    texture = eax(raster_texture_offset);
    screen = edi(from_edi() + stride);
    count = ecx(frame.bottom);
    texture = esi(from_esi() + texture);
    count = ecx(count - from_ebp());
    inc = eax(raster_increment);
    count = ecx(count - 1);
    mvlineasm1(inc, palette, count, position, texture, screen);
}

void read_wall_lane_mask(void)
{
    volatile MaskWallFrame frame;
    frame_in_ebx(&frame);
    in_cl(frame.lane);
}

unsigned copy_doubled_wall_lane(void)
{
    volatile MaskWallFrame frame;
    unsigned char mask;
    frame_in_ebx(&frame);
    mask = in_cl(from_cl() * 2);
    in_al(mask);
    frame.lane = mask;
    return from_eax();
}

int final_wall_lane_wraps(void)
{
    return from_eax() == 16;
}

#pragma aux wall_plane_port value [edx];
Dword wall_plane_port(void)
{
    return 0x3c5;
}

void advance_wall_lane_start(void)
{
    volatile MaskWallFrame frame;
    frame_in_ebx(&frame);
    ebx(frame.first);
    in_al(frame.lane);
    ebx(from_ebx() + 1);
}

extern void frame_in_ecx(volatile MaskWallFrame *);
#pragma aux frame_in_ecx = "" parm [ecx] modify exact [];
void save_wall_lane_start(void)
{
    volatile MaskWallFrame frame;
    frame_in_ecx(&frame);
    frame.first = from_ebx();
}

int wall_has_planar_step(void)
{
    volatile MaskWallFrame frame;
    frame_in_ebx(&frame);
    return frame.step == 4;
}

int wall_reached_last_lane(void)
{
    volatile MaskWallFrame frame;
    frame_in_ebx(&frame);
    return in_al(frame.lane) == frame.last_lane;
}

#pragma aux combine_final_palette_address parm [edx] [eax] value [edx];
Dword combine_final_palette_address(Dword base, Dword offset)
{
    return base + offset;
}
