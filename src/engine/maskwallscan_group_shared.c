/* Finish each lane's leading rows, then draw the shared four-column band. */
typedef unsigned long Dword;
typedef struct {
    long top[4];
    unsigned char before_common_bottom[0x20];
    long common_bottom;
    unsigned char before_destination[0x14];
    Dword destination;
    unsigned char trailing[0x18];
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
extern Dword from_eax(void), from_ecx(void), from_edx(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern void group_frame(volatile MaskWallFrame *);
#pragma aux group_frame = "" parm [ebx] modify exact [];

extern Dword mvlineasm1(Dword, Dword, Dword, Dword, Dword, Dword);
#pragma aux mvlineasm1 parm [eax] [ebx] [ecx] [edx] [esi] [edi] value [eax] modify exact [eax ebx ecx edx esi edi];
extern void mvlineasm4(Dword, Dword);
#pragma aux mvlineasm4 parm [ecx] [edi] modify exact [eax ebx ecx edx esi edi];

#define COMPARE_GROUP_TOP(name, lane, reg) \
int name(void) \
{ \
    volatile MaskWallFrame frame; \
    long top; \
    group_frame(&frame); \
    top = reg(frame.top[lane]); \
    return (long)from_ebp() <= top; \
}

COMPARE_GROUP_TOP(test_group_leading_lane_0, 0, edi)
COMPARE_GROUP_TOP(test_group_leading_lane_1, 1, ecx)
COMPARE_GROUP_TOP(test_group_leading_lane_2, 2, edx)
COMPARE_GROUP_TOP(test_group_leading_lane_3, 3, edx)

void draw_group_leading_lane_0(void)
{
    volatile MaskWallFrame frame;
    Dword destination, top, source, position, row, count, palette, increment;
    group_frame(&frame);
    destination = eax(frame.destination);
    top = ebx(frame.top[0]);
    source = esi(raster_group_texture_offsets[0]);
    position = edx(raster_group_positions[0]);
    row = edi(row_offset[from_edi()]);
    count = ecx(from_ebp());
    row = edi(row + destination);
    count = ecx(count - top);
    palette = ebx((Dword)raster_group_palettes[0]);
    increment = eax(raster_group_increments[0]);
    count = ecx(count - 1);
    raster_group_positions[0] = mvlineasm1(increment, palette, count, position, source, row);
}

void draw_group_leading_lane_1(void)
{
    volatile MaskWallFrame frame;
    Dword destination, top, source, position, row, count, palette, increment;
    group_frame(&frame);
    destination = esi(frame.destination);
    position = edx(raster_group_positions[1]);
    palette = ebx((Dword)raster_group_palettes[1]);
    top = eax(from_ecx());
    row = edi(row_offset[from_ecx()]);
    count = ecx(from_ebp());
    row = edi(row + destination);
    source = esi(raster_group_texture_offsets[1]);
    row = edi(row + 1);
    count = ecx(count - top);
    increment = eax(raster_group_increments[1]);
    count = ecx(count - 1);
    raster_group_positions[1] = mvlineasm1(increment, palette, count, position, source, row);
}

#define DRAW_TRAILING_GROUP_LEADING_LANE(name, lane) \
void name(void) \
{ \
    volatile MaskWallFrame frame; \
    Dword destination, source, position, row, count, palette, increment; \
    group_frame(&frame); \
    destination = ebx(frame.destination); \
    source = esi(raster_group_texture_offsets[lane]); \
    eax(from_edx()); \
    count = ecx(from_ebp()); \
    row = edi(row_offset[from_edx()]); \
    position = edx(raster_group_positions[lane]); \
    row = edi(row + destination); \
    count = ecx(count - from_eax()); \
    palette = ebx((Dword)raster_group_palettes[lane]); \
    increment = eax(raster_group_increments[lane]); \
    row = edi(row + lane); \
    count = ecx(count - 1); \
    raster_group_positions[lane] = mvlineasm1(increment, palette, count, position, source, row); \
}

DRAW_TRAILING_GROUP_LEADING_LANE(draw_group_leading_lane_2, 2)
DRAW_TRAILING_GROUP_LEADING_LANE(draw_group_leading_lane_3, 3)

int shared_band_has_rows(void)
{
    volatile MaskWallFrame frame;
    long bottom;
    group_frame(&frame);
    bottom = edx(frame.common_bottom);
    return (long)from_ebp() <= bottom;
}

void draw_shared_wall_band(void)
{
    volatile MaskWallFrame frame;
    Dword destination, row, count;
    group_frame(&frame);
    destination = ebx(frame.destination);
    count = ecx(from_edx());
    row = edi(row_offset[from_ebp()]);
    count = ecx(count - from_ebp());
    row = edi(row + destination);
    count = ecx(count + 1);
    mvlineasm4(count, row);
}
