/* Find the common scan range and draw individual columns when required. */
typedef unsigned long Dword;
typedef struct {
    long top[4], bottom[4];
    unsigned char before_common_bottom[0x10];
    long common_bottom;
    unsigned char before_destination[0x14];
    Dword destination;
    unsigned char before_mask[0x14];
    unsigned char invisible;
    unsigned char trailing[3];
} MaskWallFrame;

extern volatile Dword raster_group_texture_offsets[], raster_group_positions[], raster_group_increments[];
extern const unsigned char *volatile raster_group_palettes[];
extern const volatile Dword row_offset[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void),
    from_esi(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern unsigned char in_al(unsigned char), in_dl(unsigned char), from_dl(void);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux in_dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
extern void raster_frame(volatile MaskWallFrame *);
#pragma aux raster_frame = "" parm [ebx] modify exact [];

#define COMPARE_PAIR(name, member, first, second, reg, relation) \
int name(void) \
{ \
    volatile MaskWallFrame frame; \
    long a, b; \
    raster_frame(&frame); \
    a = eax(frame.member[first]); \
    b = reg(frame.member[second]); \
    return a relation b; \
}

COMPARE_PAIR(group_top_trailing_pair, top, 2, 3, ebx, <=)
COMPARE_PAIR(group_top_leading_pair, top, 0, 1, ecx, >)
COMPARE_PAIR(group_top_leading_selected, top, 0, 1, edi, >)
COMPARE_PAIR(group_top_trailing_selected, top, 2, 3, esi, >)
COMPARE_PAIR(group_bottom_leading_pair, bottom, 0, 1, ebx, <)
COMPARE_PAIR(group_bottom_leading_selected, bottom, 0, 1, esi, <)
COMPARE_PAIR(group_bottom_trailing_selected, bottom, 2, 3, ecx, <)

#pragma aux common_group_top value [ebp];
Dword common_group_top(void)
{
    return from_eax();
}

void read_last_group_bottom(void)
{
    volatile MaskWallFrame frame;
    raster_frame(&frame);
    edx(frame.bottom[3]);
}

int compare_last_group_bottom(void)
{
    volatile MaskWallFrame frame;
    long row;
    raster_frame(&frame);
    row = eax(frame.bottom[2]);
    return row >= (long)from_edx();
}

int leading_rows_before_trailing(void)
{
    return (long)from_eax() <= (long)from_edx();
}

#pragma aux common_group_bottom parm [eax];
int common_group_bottom(long bottom)
{
    volatile MaskWallFrame frame;
    unsigned char mask;
    raster_frame(&frame);
    mask = in_dl(frame.invisible);
    frame.common_bottom = bottom;
    return mask != 0;
}

int group_has_shared_rows(void)
{
    return (long)from_ebp() < (long)from_eax();
}

#pragma aux choose_group_row_eax value [edx];
Dword choose_group_row_eax(void) { return from_eax(); }

#pragma aux choose_group_row_ebx value [edx];
Dword choose_group_row_ebx(void) { return from_ebx(); }

Dword group_row_ecx(void) { return from_ecx(); }
Dword group_row_ebx(void) { return from_ebx(); }
Dword group_row_esi(void) { return from_esi(); }
Dword group_row_edi(void) { return from_edi(); }

#define READ_CLIP_BIT(name, bit) \
Dword name(void) \
{ \
    volatile MaskWallFrame frame; \
    unsigned char mask; \
    raster_frame(&frame); \
    mask = in_al(frame.invisible); \
    in_al(mask & bit); \
    return from_eax() & 255; \
}

READ_CLIP_BIT(group_lane_0_clipped, 1)
READ_CLIP_BIT(group_lane_1_clipped, 2)
READ_CLIP_BIT(group_lane_2_clipped, 4)
READ_CLIP_BIT(group_lane_3_clipped, 8)

extern void mvlineasm1(Dword, Dword, Dword, Dword, Dword, Dword);
#pragma aux mvlineasm1 parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

void draw_group_lane_0(void)
{
    volatile MaskWallFrame frame;
    Dword top, screen, source, y, offset, count, palette, increment;
    raster_frame(&frame);
    top = eax(frame.top[0]);
    screen = ecx(frame.destination);
    source = esi(raster_group_texture_offsets[0]);
    offset = edi(row_offset[top]);
    y = edx(raster_group_positions[0]);
    screen = edi(screen + offset);
    count = ecx(frame.bottom[0]);
    palette = ebx((Dword)raster_group_palettes[0]);
    count = ecx(count - top);
    increment = eax(raster_group_increments[0]);
    mvlineasm1(increment, palette, count, y, source, screen);
}

#define DRAW_ODD_GROUP_LANE(name, lane) \
void name(void) \
{ \
    volatile MaskWallFrame frame; \
    Dword top, other_top, screen, source, y, offset, count, palette, increment; \
    raster_frame(&frame); \
    top = eax(frame.top[lane]); \
    count = ecx(frame.bottom[lane]); \
    other_top = ebx(frame.top[lane]); \
    source = esi(raster_group_texture_offsets[lane]); \
    y = edx(raster_group_positions[lane]); \
    offset = edi(row_offset[top]); \
    count = ecx(count - other_top); \
    screen = eax(frame.destination); \
    palette = ebx((Dword)raster_group_palettes[lane]); \
    screen = edi(screen + offset); \
    increment = eax(raster_group_increments[lane]); \
    screen = edi(screen + lane); \
    mvlineasm1(increment, palette, count, y, source, screen); \
}

DRAW_ODD_GROUP_LANE(draw_group_lane_1, 1)
DRAW_ODD_GROUP_LANE(draw_group_lane_3, 3)

void draw_group_lane_2(void)
{
    volatile MaskWallFrame frame;
    Dword top, screen, source, y, offset, count, palette, increment;
    raster_frame(&frame);
    top = eax(frame.top[2]);
    screen = ecx(frame.destination);
    source = esi(raster_group_texture_offsets[2]);
    y = edx(raster_group_positions[2]);
    offset = edi(row_offset[top]);
    palette = ebx((Dword)raster_group_palettes[2]);
    screen = edi(screen + offset);
    count = ecx(frame.bottom[2]);
    screen = edi(screen + 2);
    count = ecx(count - top);
    increment = eax(raster_group_increments[2]);
    mvlineasm1(increment, palette, count, y, source, screen);
}
