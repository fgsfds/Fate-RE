/* Draw the rows after the common band and advance the four-column group. */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_bottom[0x10];
    long bottom[4];
    unsigned char before_extent[4];
    long extent, last;
    unsigned char before_common_bottom[4];
    long common_bottom;
    unsigned char before_step[0x10];
    long step;
    Dword destination;
    unsigned char before_column[4];
    long column;
    unsigned char trailing[0x10];
} MaskWallFrame;

extern volatile Dword raster_group_positions[], raster_group_texture_offsets[], raster_group_increments[];
extern const unsigned char *volatile raster_group_palettes[];
extern const volatile Dword row_offset[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ecx(void), from_esi(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern void group_frame(volatile MaskWallFrame *);
#pragma aux group_frame = "" parm [ebx] modify exact [];

extern Dword mvlineasm1(Dword, Dword, Dword, Dword, Dword, Dword);
#pragma aux mvlineasm1 parm [eax] [ebx] [ecx] [edx] [esi] [edi] value [eax] modify exact [eax ebx ecx edx esi edi];


void read_trailing_band_bottom(void)
{
    volatile MaskWallFrame frame;
    group_frame(&frame);
    eax(frame.common_bottom);
}

#pragma aux read_trailing_band_destination value [ebp];
Dword read_trailing_band_destination(void)
{
    volatile MaskWallFrame frame;
    group_frame(&frame);
    return frame.destination;
}

void stage_first_trailing_lane(void)
{
    volatile MaskWallFrame frame;
    group_frame(&frame);
    esi(frame.common_bottom);
    ecx(row_offset[from_eax() + 1]);
    eax(frame.bottom[0]);
}

#pragma aux place_trailing_row_destination value [ebp];
Dword place_trailing_row_destination(void)
{
    return from_ebp() + from_ecx();
}

int trailing_first_lane_has_rows(void)
{
    return (long)from_eax() > (long)from_esi();
}

void draw_first_trailing_lane(void)
{
    volatile MaskWallFrame frame;
    Dword common, source, position, count, palette, increment, screen;
    group_frame(&frame);
    common = edi(frame.common_bottom);
    source = esi(raster_group_texture_offsets[0]);
    position = edx(raster_group_positions[0]);
    count = ecx(from_eax());
    palette = ebx((Dword)raster_group_palettes[0]);
    count = ecx(count - common);
    increment = eax(raster_group_increments[0]);
    count = ecx(count - 1);
    screen = edi(from_ebp());
    mvlineasm1(increment, palette, count, position, source, screen);
}

#define COMPARE_TRAILING_LANE(name, lane) \
int name(void) \
{ \
    volatile MaskWallFrame frame; \
    long bottom; \
    group_frame(&frame); \
    bottom = eax(frame.bottom[lane]); \
    return bottom > frame.common_bottom; \
}

COMPARE_TRAILING_LANE(test_trailing_lane_1, 1)
COMPARE_TRAILING_LANE(test_trailing_lane_2, 2)
COMPARE_TRAILING_LANE(test_trailing_lane_3, 3)

#define DRAW_TRAILING_ODD_LANE(name, lane) \
void name(void) \
{ \
    volatile MaskWallFrame frame; \
    Dword common, source, position, count, palette, increment, screen; \
    group_frame(&frame); \
    common = ebx(frame.common_bottom); \
    source = esi(raster_group_texture_offsets[lane]); \
    position = edx(raster_group_positions[lane]); \
    screen = edi(from_ebp() + lane); \
    count = ecx(from_eax()); \
    increment = eax(raster_group_increments[lane]); \
    count = ecx(count - common); \
    palette = ebx((Dword)raster_group_palettes[lane]); \
    count = ecx(count - 1); \
    mvlineasm1(increment, palette, count, position, source, screen); \
}

DRAW_TRAILING_ODD_LANE(draw_trailing_lane_1, 1)
DRAW_TRAILING_ODD_LANE(draw_trailing_lane_3, 3)

void draw_trailing_lane_2(void)
{
    volatile MaskWallFrame frame;
    Dword common, source, position, count, palette, increment, screen;
    group_frame(&frame);
    source = esi(raster_group_texture_offsets[2]);
    position = edx(raster_group_positions[2]);
    palette = ebx((Dword)raster_group_palettes[2]);
    count = ecx(from_eax());
    common = eax(frame.common_bottom);
    screen = edi(from_ebp() + 2);
    count = ecx(count - common);
    increment = eax(raster_group_increments[2]);
    count = ecx(count - 1);
    mvlineasm1(increment, palette, count, position, source, screen);
}

void advance_masked_group(void)
{
    volatile MaskWallFrame frame;
    Dword step, column, next_pixel;
    group_frame(&frame);
    step = eax(frame.step);
    column = ecx(frame.column);
    next_pixel = esi(frame.destination);
    step = eax(step << 2);
    next_pixel = esi(next_pixel + 4);
    column = ecx(column + step);
    frame.destination = next_pixel;
    frame.column = column;
}

int fits_masked_group(void)
{
    volatile MaskWallFrame frame;
    long last, extent, column;
    group_frame(&frame);
    last = eax(frame.last);
    extent = ecx(frame.extent);
    column = esi(frame.column);
    last = eax((Dword)last - extent);
    return last >= column;
}
