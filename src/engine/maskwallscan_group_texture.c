/* Compute each visible masked-wall lane's source column and vertical mapping.
 * The private Watcom functions supply checked slices of the shared scan frame.
 */
typedef unsigned long Dword;
typedef struct {
    long top[4];
    unsigned char before_height[0x3c];
    long height;
    unsigned char before_width[4];
    long width;
    unsigned char before_tables[0x1c];
    const volatile long *depth, *texture_x;
} MaskWallFrame;

extern const volatile long globalxpanning, globalyscale, globalhoriz, globalzd;
extern const volatile short globalpicnum;
extern const unsigned char *const volatile waloff[];
extern volatile Dword raster_group_texture_offsets[], raster_group_increments[], raster_group_positions[];

extern Dword eax(Dword), ecx(Dword), edx(Dword), esi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_esi(void),
    from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern void maskwall_frame(volatile MaskWallFrame *);
#pragma aux maskwall_frame = "" parm [ebx] modify exact [];
extern unsigned char in_cl(unsigned char);
#pragma aux in_cl = "" parm [cl] value [cl] modify exact [];

#pragma aux take_group_column value [ebp];
Dword take_group_column(void)
{
    return from_ebx();
}

void read_group_texture_table(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    ecx((Dword)frame.texture_x);
}

#pragma aux scale_group_column_index value [ebp];
Dword scale_group_column_index(void)
{
    return from_ebp() << 2;
}

#pragma aux index_group_texture_table value [ebp];
Dword index_group_texture_table(void)
{
    return from_ebp() + from_ecx();
}

#pragma aux read_group_texture_column value [ebp];
long read_group_texture_column(void)
{
    esi(globalxpanning);
    return *(const volatile long *)from_ebp();
}

#pragma aux pan_group_texture_column value [ebp];
Dword pan_group_texture_column(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    eax(frame.width);
    return from_ebp() + from_esi();
}

int group_column_within_width(void)
{
    return (long)from_ebp() < (long)from_eax();
}

void prepare_group_texture_division(void)
{
    volatile MaskWallFrame frame;
    Dword input;
    maskwall_frame(&frame);
    esi(frame.width);
    input = edx(from_ebp());
    eax(input);
    edx((long)input >> 31);
}

#pragma aux group_texture_remainder value [ebp];
Dword group_texture_remainder(void)
{
    return from_edx();
}

#pragma aux mask_group_texture_column value [ebp];
Dword mask_group_texture_column(void)
{
    return from_ebp() & from_eax();
}

#pragma aux multiply_group_texture_offset value [ebp];
Dword multiply_group_texture_offset(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    return from_ebp() * frame.height;
}

#pragma aux shift_group_texture_offset value [ebp];
Dword shift_group_texture_offset(void)
{
    volatile MaskWallFrame frame;
    unsigned char count;
    maskwall_frame(&frame);
    count = in_cl((unsigned char)frame.height);
    return from_ebp() << count;
}

#pragma aux group_texture_base value [ebp];
Dword group_texture_base(void)
{
    long tile;
    Dword base;
    tile = eax(globalpicnum);
    base = ecx((Dword)waloff[tile]);
    return from_ebp() + base;
}

void save_group_texture_pointer(void)
{
    raster_group_texture_offsets[from_edi()] = from_ebp();
}

void read_group_depth_table(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    esi((Dword)frame.depth);
}

#pragma aux index_group_depth_table value [ebp];
Dword index_group_depth_table(void)
{
    return from_ebp() + from_esi();
}

#pragma aux read_group_depth value [ebp];
long read_group_depth(void)
{
    edx(globalyscale);
    return *(const volatile long *)from_ebp();
}

#pragma aux scale_group_depth value [ebp];
Dword scale_group_depth(void)
{
    return from_ebp() * from_edx();
}

void save_group_vertical_step(void)
{
    ecx(globalhoriz);
    raster_group_increments[from_edi()] = from_ebp();
}

#pragma aux group_vertical_origin value [ebp];
Dword group_vertical_origin(void)
{
    volatile MaskWallFrame frame;
    maskwall_frame(&frame);
    return (Dword)frame.top[from_edi()] - from_ecx();
}

#pragma aux scale_group_vertical_origin value [ebp];
Dword scale_group_vertical_origin(void)
{
    Dword increment;
    increment = esi(raster_group_increments[from_edi()]);
    return (from_ebp() + 1) * increment;
}

#pragma aux offset_group_vertical_origin value [ebp];
Dword offset_group_vertical_origin(void)
{
    Dword z;
    z = edx(globalzd);
    return from_ebp() + z;
}

void save_group_vertical_origin(void)
{
    raster_group_positions[from_edi()] = from_ebp();
}
