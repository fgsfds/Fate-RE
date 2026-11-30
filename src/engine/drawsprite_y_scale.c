/* Set the face-sprite Z bounds and the rasterizer's signed Y scale. */
typedef struct {
    unsigned char before_z[8];
    long z;
    unsigned char before_repeat[9];
    unsigned char y_repeat;
} Sprite;

typedef struct {
    unsigned char before_bottom[0x34];
    unsigned long bottom;
    unsigned char before_flags[0x2c];
    unsigned long flags;
    unsigned char before_sprite[4];
    const volatile Sprite *sprite;
    unsigned char before_height[0x2c];
    unsigned long height;
    unsigned char before_y_offset[0x10];
    unsigned long y_offset;
} VerticalRasterFrame;

typedef union {
    unsigned long word;
    unsigned short half[2];
    unsigned char bytes[4];
} Word;

extern volatile short height_bits;
extern volatile long view_z, raster_y_scale, raster_z_delta;
extern void frame_address(volatile VerticalRasterFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long origin_in_ebp(void);
#pragma aux origin_in_ebp = "" value [ebp] modify exact [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
extern unsigned char in_bl(unsigned char);
#pragma aux in_bl = "" parm [bl] value [bl] modify exact [];
extern unsigned char in_bh(unsigned char);
#pragma aux in_bh = "" parm [bh] value [bh] modify exact [];
extern void divide_constants(unsigned long, unsigned long);
#pragma aux divide_constants = "" parm [eax] [edx] modify exact [];

#pragma aux raster_y_offset_in_ebp parm [eax] value [ebp];
unsigned long raster_y_offset_in_ebp(unsigned long offset)
{
    volatile VerticalRasterFrame frame;
    frame_address(&frame);
    frame.y_offset = offset;
    return frame.y_offset;
}

#pragma aux origin_inputs parm [eax] value [edx];
unsigned long origin_inputs(const volatile Sprite *sprite)
{
    volatile VerticalRasterFrame frame;
    Word repeat;
    frame_address(&frame);
    frame.sprite = sprite;
    sprite = (const volatile Sprite *)in_eax((unsigned long)frame.sprite);
    repeat.word = in_edx(0);
    repeat.bytes[0] = sprite->y_repeat;
    return repeat.word;
}

#pragma aux origin_repeat_product parm [edx] value [ebp];
unsigned long origin_repeat_product(unsigned long repeat)
{
    return origin_in_ebp() * repeat;
}

#pragma aux origin_to_world_units value [ebp];
unsigned long origin_to_world_units(void)
{
    return origin_in_ebp() << 2;
}

#pragma aux sprite_origin parm [eax] value [ebp];
unsigned long sprite_origin(const volatile Sprite *sprite)
{
    return (unsigned long)sprite->z - origin_in_ebp();
}

#pragma aux center_flag parm [eax] value [eax];
int center_flag(unsigned long flags)
{
    volatile VerticalRasterFrame frame;
    frame_address(&frame);
    frame.flags = flags;
    return (in_bl(*(volatile unsigned char *)&frame.flags) & 128) != 0;
}

#pragma aux projection_exponent parm [ebx] value [ecx];
long projection_exponent(unsigned long previous)
{
    Word height;
    unsigned long remaining = in_eax(32);
    height.word = in_ebx(previous);
    height.half[0] = height_bits;
    remaining = in_eax(remaining - height.word);
    height_bits = (short)remaining;
    return (short)remaining;
}

#pragma aux y_scale_inputs parm [eax] [ecx] value [ebx];
unsigned long y_scale_inputs(const volatile Sprite *sprite, unsigned long shift)
{
    volatile VerticalRasterFrame frame;
    Word repeat;
    unsigned char value;
    frame_address(&frame);
    frame.sprite = sprite;
    sprite = (const volatile Sprite *)in_eax((unsigned long)frame.sprite);
    repeat.word = in_ebx(0);
    value = in_al(sprite->y_repeat);
    shift = in_ecx(shift - 19UL);
    repeat.bytes[0] = value;
    divide_constants(in_eax(512), 512);
    return repeat.word;
}

#pragma aux vertical_scale parm [eax] [edx];
void vertical_scale(unsigned long scale, unsigned long bottom)
{
    volatile VerticalRasterFrame frame;
    unsigned long z;
    frame_address(&frame);
    frame.bottom = bottom;
    bottom = in_ebx(frame.bottom);
    scale = in_edx(scale);
    raster_y_scale = in_eax(scale);
    z = in_eax(view_z);
    z = in_eax(z - bottom);
    z = in_eax(z * scale);
    raster_z_delta = in_eax(z << 8);
}

#pragma aux vertical_flip_flag parm [eax] value [eax];
int vertical_flip_flag(unsigned long flags)
{
    volatile VerticalRasterFrame frame;
    frame_address(&frame);
    frame.flags = flags;
    flags = in_eax(frame.flags & 8UL);
    return flags > 0;
}

#pragma aux flip_vertical_scale parm [edx];
void flip_vertical_scale(unsigned long scale)
{
    unsigned long z;
    scale = in_ecx(scale);
    z = in_eax(view_z);
    scale = in_ecx(0UL - scale);
    z = in_eax(z - origin_in_ebp());
    z = in_eax(z * scale);
    z = in_eax(z << 8);
    raster_y_scale = scale;
    raster_z_delta = z;
}


#pragma aux centered_origin_delta parm [eax] [edx] value [eax];
unsigned long centered_origin_delta(unsigned long height, unsigned long repeat)
{
    volatile VerticalRasterFrame frame;
    frame_address(&frame);
    frame.height = height;
    height = in_eax(frame.height);
    height = in_eax(height * repeat);
    return height * 2UL;
}

#pragma aux add_origin_delta parm [eax] value [ebp];
unsigned long add_origin_delta(unsigned long adjustment)
{
    return origin_in_ebp() + adjustment;
}

#pragma aux odd_tile_height parm [eax] value [eax];
int odd_tile_height(unsigned long height)
{
    volatile VerticalRasterFrame frame;
    frame_address(&frame);
    frame.height = height;
    return (in_bh(*(volatile unsigned char *)&frame.height) & 1) != 0;
}

#pragma aux odd_tile_center_offset parm [edx] value [eax];
unsigned long odd_tile_center_offset(unsigned long repeat)
{
    return repeat * 2UL;
}
