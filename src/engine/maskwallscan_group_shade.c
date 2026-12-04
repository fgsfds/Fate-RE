/* Select four masked-wall shade tables, sharing the outer table when valid. */
typedef unsigned long Dword;
typedef struct {
    unsigned char before_extent[0x24];
    long extent;
    unsigned char before_palette[4];
    const unsigned char *palette;
    unsigned char before_step[0x14];
    long step;
    unsigned char before_first[8];
    long first;
    unsigned char before_invisible[0xc];
    unsigned char invisible;
    unsigned char before_depth[0x13];
    const volatile long *depth;
} MaskWallFrame;

extern const volatile long globvis, globalshade;
extern const unsigned char *volatile raster_palette, *volatile group_palette_1,
    *volatile group_palette_2, *volatile group_palette_3;
extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_esi(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
extern void group_shade_frame(volatile MaskWallFrame *);
#pragma aux group_shade_frame = "" parm [ebx] modify exact [];

unsigned long clear_group_mask_high(void)
{
    return 0;
}

int group_is_fully_clipped(void)
{
    volatile MaskWallFrame frame;
    group_shade_frame(&frame);
    in_al(frame.invisible);
    return from_eax() == 15;
}

void stage_group_shade_first_column(void)
{
    volatile MaskWallFrame frame;
    Dword column, depth;
    group_shade_frame(&frame);
    column = eax(frame.first);
    depth = esi((Dword)frame.depth);
    column = eax(column << 2);
    eax(column + depth);
}

#pragma aux sample_group_shade_column parm [eax];
long sample_group_shade_column(const volatile long *address)
{
    long sample;
    ebx(globvis);
    sample = eax(*address);
    ecx(globalshade);
    return sample;
}

#pragma aux publish_left_group_shade parm [eax];
void publish_left_group_shade(long shade)
{
    volatile MaskWallFrame frame;
    Dword base, offset, extent, first;
    group_shade_frame(&frame);
    base = edx((Dword)frame.palette);
    offset = eax((Dword)shade << 8);
    extent = edi(frame.extent);
    base = edx(base + offset);
    first = eax(frame.first);
    first = eax(first + extent);
    first = eax(first << 2);
    eax(first + from_esi());
    raster_palette = (const unsigned char *)base;
}

#pragma aux compare_outer_group_shades parm [eax];
int compare_outer_group_shades(long shade)
{
    volatile MaskWallFrame frame;
    Dword base, offset, left;
    group_shade_frame(&frame);
    base = edx((Dword)frame.palette);
    offset = eax((Dword)shade << 8);
    base = edx(base + offset);
    left = eax((Dword)raster_palette);
    group_palette_3 = (const unsigned char *)base;
    return left == base;
}

Dword group_edges_clipped(void)
{
    volatile MaskWallFrame frame;
    unsigned char state;
    group_shade_frame(&frame);
    state = in_al(frame.invisible);
    in_al(state & 9);
    return from_eax() & 255;
}

void share_group_shade(void)
{
    const unsigned char *palette;
    palette = (const unsigned char *)eax((Dword)raster_palette);
    group_palette_1 = palette;
    group_palette_2 = palette;
}

void stage_group_shade_inner_column(void)
{
    volatile MaskWallFrame frame;
    Dword column, step, depth;
    group_shade_frame(&frame);
    column = eax(frame.first);
    step = esi(frame.step);
    column = eax(column + step);
    depth = edi((Dword)frame.depth);
    column = eax(column << 2);
    eax(column + depth);
}

#pragma aux read_group_shade_first value [ebp];
long read_group_shade_first(void)
{
    volatile MaskWallFrame frame;
    group_shade_frame(&frame);
    return frame.first;
}

#pragma aux stage_second_group_inner_shade parm [eax];
void stage_second_group_inner_shade(long shade)
{
    volatile MaskWallFrame frame;
    Dword base, offset, column;
    group_shade_frame(&frame);
    base = edx((Dword)frame.palette);
    offset = eax((Dword)shade << 8);
    base = edx(base + offset);
    column = eax(from_esi() * 2UL);
    column = eax(column + from_ebp());
    column = eax(column << 2);
    eax(column + from_edi());
    group_palette_1 = (const unsigned char *)base;
}

#pragma aux publish_second_group_inner_shade parm [eax];
void publish_second_group_inner_shade(long shade)
{
    volatile MaskWallFrame frame;
    Dword base, offset;
    group_shade_frame(&frame);
    base = edx((Dword)frame.palette);
    offset = eax((Dword)shade << 8);
    group_palette_2 = (const unsigned char *)edx(base + offset);
}
