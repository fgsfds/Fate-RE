/* Stage the palette and texture address for a single masked-wall column. */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_shade_table[0x2c];
    const unsigned char *shade_table;
    unsigned char before_packing[4];
    long shift_texture_row, mask_texture_column;
    unsigned char before_height[0x10];
    long height, column, width;
    unsigned char before_depth[0x1c];
    const volatile long *column_depth, *column_texture_x;
} MaskWallFrame;

extern const volatile long globvis, globalshade, globalxpanning;
extern const unsigned char *volatile raster_palette;
extern volatile Dword raster_texture_offset;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_esi(void), from_ecx(void), from_ebp(void), from_edx(void);
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];

extern void maskwall_frame(volatile MaskWallFrame *);
#pragma aux maskwall_frame = "" parm [edi] modify exact [];
extern void maskwall_frame_ecx(volatile MaskWallFrame *);
#pragma aux maskwall_frame_ecx = "" parm [ecx] modify exact [];

extern long getpalookup(long, long);
#pragma aux getpalookup parm [eax] [edx] value [eax] modify exact [eax];

long maskwall_read_depth(void)
{
    volatile MaskWallFrame frame;
    const volatile long *depth;
    Dword column;
    long sample;
    maskwall_frame(&frame);
    column = esi(frame.column);
    depth = (const volatile long *)eax((Dword)frame.column_depth);
    column = esi(column << 2);
    ebx(globvis);
    sample = eax(*(const volatile long *)((Dword)depth + column));
    ecx(globalshade);
    return sample;
}

#pragma aux maskwall_shade_palette parm [eax];
long maskwall_shade_palette(long scale)
{
    return getpalookup(scale, from_ecx());
}

#pragma aux maskwall_column_texture parm [eax];
int maskwall_column_texture(long shade)
{
    volatile MaskWallFrame frame;
    Dword palette, offset, column, base;
    long texture_x, panning, width;
    maskwall_frame(&frame);
    palette = edx((Dword)frame.shade_table);
    offset = eax((Dword)shade << 8);
    base = ebx((Dword)frame.column_texture_x);
    palette = edx(palette + offset);
    column = esi(from_esi() + base);
    raster_palette = (const unsigned char *)palette;
    panning = ecx(globalxpanning);
    texture_x = eax(*(const volatile long *)column);
    texture_x = eax((Dword)texture_x + panning);
    width = esi(frame.width);
    raster_texture_offset = texture_x;
    return texture_x < width;
}

int maskwall_column_uses_mask(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    return frame.mask_texture_column != 0;
}

#pragma aux maskwall_texture_dividend_high parm [eax] value [edx];
long maskwall_texture_dividend_high(long texture_x)
{
    return texture_x >> 31;
}

void maskwall_publish_column_remainder(void)
{
    raster_texture_offset = from_edx();
}

#pragma aux maskwall_wrap_column parm [eax] [esi] value [ebp];
Dword maskwall_wrap_column(Dword texture_x, Dword mask)
{
    return texture_x & mask;
}

void maskwall_publish_wrapped_column(void)
{
    raster_texture_offset = from_ebp();
}

int maskwall_row_uses_shift(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    return frame.shift_texture_row != 0;
}

void maskwall_scale_texture_column(void)
{
    volatile MaskWallFrame frame;
    Dword height, offset;
    maskwall_frame_ecx(&frame);
    height = edi(frame.height);
    offset = eax(raster_texture_offset);
    raster_texture_offset = eax(offset * height);
}

extern unsigned char texture_shift_count(unsigned char);
#pragma aux texture_shift_count = "" parm [cl] value [cl] modify exact [];
void maskwall_shift_texture_column(void)
{
    volatile MaskWallFrame frame;
    unsigned char shift;
    maskwall_frame(&frame);
    shift = texture_shift_count((unsigned char)frame.height);
    raster_texture_offset <<= shift;
}
