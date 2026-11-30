/* Compute the masked-wall visibility, tile exponent, and vertical scale.
 * The original stack argument loads and wide visibility multiply remain in assembly. */
extern volatile short picture, wall_shift, tile_height[];
extern volatile unsigned char picture_size[];
extern volatile long pow2long[];

extern int as_eax(int);
#pragma aux as_eax = "" parm [eax] value [eax] modify exact [];
extern int as_edx(int);
#pragma aux as_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long as_scale_ebx(unsigned long);
#pragma aux as_scale_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long as_scale_edi(unsigned long);
#pragma aux as_scale_edi = "" parm [edi] value [edi] modify exact [];

void scale_tile(void)
{
    int tile = as_eax(picture);
    int packed = as_edx(picture_size[tile]);
    int height;
    wall_shift = (short)(packed >> 4);
    height = as_edx(tile_height[tile]);
    if (height != pow2long[as_eax(wall_shift)])
        ++wall_shift;
}

extern volatile unsigned long masked_view_z, masked_yscale, base_visibility, wall_visibility;
#pragma aux masked_ceiling_product parm [edx] value [eax];
unsigned long masked_ceiling_product(unsigned long height)
{
    unsigned long view = masked_view_z;
    unsigned long scale = as_scale_ebx(masked_yscale);
    return (view - height) * scale;
}

#pragma aux masked_floor_product parm [esi] value [eax];
unsigned long masked_floor_product(unsigned long height)
{
    unsigned long view = masked_view_z;
    unsigned long scale = as_scale_edi(masked_yscale);
    return (view - height) * scale;
}

void masked_visibility_base(void)
{
    wall_visibility = base_visibility;
}

extern volatile unsigned char orientation;
extern unsigned long as_scale_eax(unsigned long);
#pragma aux as_scale_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long as_ecx(unsigned long);
#pragma aux as_ecx = "" parm [ecx] value [ecx] modify exact [];
extern short as_cx(short);
#pragma aux as_cx = "" parm [cx] value [cx] modify exact [];
extern unsigned char as_cl(unsigned char);
#pragma aux as_cl = "" parm [cl] value [cl] modify exact [];

void invert_shift(void)
{
    unsigned long base = as_scale_eax(32);
    short exp = as_cx(wall_shift);
    wall_shift = (short)(base - exp);
}

#pragma aux compute_vertical_scale parm [edi] value [eax];
int compute_vertical_scale(const volatile unsigned char *wall)
{
    unsigned long count = as_ecx(wall_shift);
    union { unsigned long whole; unsigned char repeat; } texel;
    unsigned long scale;
    unsigned char flags;
    texel.whole = as_scale_eax(0);
    count = as_ecx(count - 19UL);
    texel.repeat = wall[23];
    /* The processor masks the shift count in the placed instruction. */
    scale = as_scale_eax(texel.whole << (count & 31));
    flags = as_cl(orientation);
    masked_yscale = scale;
    return (flags & 4) != 0;
}

extern unsigned char as_bh(unsigned char);
#pragma aux as_bh = "" parm [bh] value [bh] modify exact [];
extern unsigned char as_al(unsigned char);
#pragma aux as_al = "" parm [al] value [al] modify exact [];
extern unsigned char visibility_in_bh(void);
#pragma aux visibility_in_bh = "" value [bh] modify exact [];

#pragma aux wall_visibility_sample parm [eax] value [eax];
int wall_visibility_sample(const volatile unsigned char *sector)
{
    unsigned char sample = as_bh(sector[32]);
    return sample != 0;
}

#pragma aux wall_visibility_bias value [ebx];
unsigned long wall_visibility_bias(void)
{
    unsigned char bias = as_al(visibility_in_bh());
    bias = as_al((unsigned char)(bias + 16));
    return bias;
}

#pragma aux wall_visibility_value value [eax];
unsigned long wall_visibility_value(void)
{
    return wall_visibility;
}

#pragma aux wall_visibility_store parm [eax];
void wall_visibility_store(unsigned long visibility)
{
    wall_visibility = visibility;
}
