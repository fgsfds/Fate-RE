/* Stage the opaque rasterizer's texture, palette and framebuffer registers.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    long top;
    unsigned char before_bottom[12];
    long bottom;
    unsigned char before_destination[0x34];
    Dword destination;
    unsigned char before_width[8];
    long width;
    unsigned char before_depth[0x1c];
    const volatile long *depth;
} OpaqueWallFrame;

extern const volatile long globalshade, globalxpanning, globalyscale, globalhoriz, globalzd;
extern const unsigned char *const volatile waloff[];
extern const volatile Dword row_offset[];
extern volatile Dword raster_texture_offset, raster_increment, raster_position;
extern volatile Dword raster_group_positions[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword rax(void), rbx(void), rcx(void), rdx(void), rsi(void), rdi(void), rbp(void);
#pragma aux rax = "" value [eax] modify exact [];
#pragma aux rbx = "" value [ebx] modify exact [];
#pragma aux rcx = "" value [ecx] modify exact [];
#pragma aux rdx = "" value [edx] modify exact [];
#pragma aux rsi = "" value [esi] modify exact [];
#pragma aux rdi = "" value [edi] modify exact [];
#pragma aux rbp = "" value [ebp] modify exact [];
extern void opaque_frame(volatile OpaqueWallFrame *);
#pragma aux opaque_frame = "" parm [edi] modify exact [];

long read_opaque_column_shade(void)
{
    const volatile long *depth = (const volatile long *)rax();
    long value = eax(depth[rsi()]);
    ecx(globalshade);
    return value;
}

int stage_opaque_texture_x(void)
{
    volatile OpaqueWallFrame frame;
    const volatile long *columns;
    long pan, x, width;
    opaque_frame(&frame);
    pan = edx(globalxpanning);
    columns = (const volatile long *)rax();
    x = eax(columns[rsi()]);
    x = eax((Dword)x + pan);
    width = ebx(frame.width);
    raster_texture_offset = x;
    return x < width;
}

void wrap_opaque_texture_x(void)
{
    Dword x = esi(rax());
    raster_texture_offset = esi(x & rbx());
}

void wrap_opaque_remainder_texture_x(void)
{
    Dword x = ecx(rax());
    raster_texture_offset = ecx(x & rdx());
}

void scale_opaque_texture_offset(void)
{
    Dword x = eax(rax() * rdx());
    raster_texture_offset = x;
}

void record_opaque_vertical_step(void)
{
    volatile OpaqueWallFrame frame;
    Dword depth, column, scale;
    opaque_frame(&frame);
    depth = ebx((Dword)frame.depth);
    column = eax(rax() << 2);
    column = eax(column + depth);
    scale = ecx(globalyscale);
    depth = eax(*(const volatile long *)column);
    depth = eax(depth * scale);
    esi(globalhoriz);
    raster_increment = depth;
}

extern void opaque_frame_ebx(volatile OpaqueWallFrame *);
#pragma aux opaque_frame_ebx = "" parm [ebx] modify exact [];

void stage_opaque_raster_position(void)
{
    volatile OpaqueWallFrame frame;
    Dword row, increment;
    opaque_frame_ebx(&frame);
    row = eax(rax() - rsi());
    increment = edi(raster_increment);
    row = eax(row + 1);
    eax(row * increment);
    edx(globalzd);
    ecx(frame.bottom);
    esi(raster_texture_offset);
    edi(frame.destination);
}

#pragma aux opaque_row_screen_offset value [ebp];
Dword opaque_row_screen_offset(void)
{
    return row_offset[rax()];
}

void stage_opaque_texture_base(void)
{
    Dword base;
    base = ebx((Dword)waloff[rdx()]);
    edx(raster_position);
    esi(rsi() + base);
}

extern Dword prevlineasm1(Dword, Dword, Dword, Dword, Dword, Dword);
#pragma aux prevlineasm1 parm [eax] [ebx] [ecx] [edx] [esi] [edi] value [eax] modify exact [eax ebx ecx edx edi];
extern Dword vlineasm1(Dword, Dword, Dword, Dword, Dword, Dword);
#pragma aux vlineasm1 parm [eax] [ebx] [ecx] [edx] [esi] [edi] value [eax] modify exact [eax ebx ecx edx edi];

Dword draw_opaque_column(void)
{
    return vlineasm1(rax(), rbx(), rcx(), rdx(), rsi(), rdi());
}

Dword draw_short_opaque_column(void)
{
    return prevlineasm1(rax(), rbx(), rcx(), rdx(), rsi(), rdi());
}

#define SAVE_OPAQUE_LANE_POSITION(name, lane) \
void name(void) \
{ \
    raster_group_positions[lane] = prevlineasm1(rax(), rbx(), rcx(), rdx(), rsi(), rdi()); \
}

SAVE_OPAQUE_LANE_POSITION(draw_opaque_leading_lane_0, 0)
SAVE_OPAQUE_LANE_POSITION(draw_opaque_leading_lane_1, 1)
SAVE_OPAQUE_LANE_POSITION(draw_opaque_leading_lane_2, 2)
SAVE_OPAQUE_LANE_POSITION(draw_opaque_leading_lane_3, 3)

extern void vlineasm4(Dword, Dword);
#pragma aux vlineasm4 parm [ecx] [edi] modify exact [eax ebx ecx edx esi edi];

void draw_opaque_shared_rows(void)
{
    vlineasm4(rcx(), rdi());
}
