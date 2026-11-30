/* Stage wall-sprite depth steps, vertical origin, and renderer scale. */
typedef struct {
    unsigned char before_z[8];
    long z;
    unsigned char before_repeat[9];
    unsigned char y_repeat;
} WallSprite;

typedef struct {
    unsigned char before_depths[0x24];
    long right_depth, right_side, left_depth, left_side;
    unsigned long bottom;
    unsigned char before_flags[0x2c];
    unsigned long flags, depth;
    const volatile WallSprite *sprite;
    unsigned char before_y_offset[0x40];
    unsigned long y_offset;
} WallRenderFrame;

typedef union {
    unsigned long raw;
    unsigned char bytes[4];
} Word;

extern volatile long wall_first_side, wall_first_depth, wall_last_side, wall_last_depth;
extern const volatile long left_clip_depth, right_clip_depth, projection, left_screen, right_screen, view_z;
extern volatile long raster_y_scale, raster_z_delta;
extern void frame_address(volatile WallRenderFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];
extern void frame_address_ecx(volatile WallRenderFrame *);
#pragma aux frame_address_ecx = "" parm [ecx] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long in_edi(unsigned long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long in_esi(unsigned long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned long from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern void divide_inputs(unsigned long, unsigned long, unsigned long);
#pragma aux divide_inputs = "" parm [eax] [edx] [ebx] modify exact [];
extern void share_depth_steps(unsigned long, unsigned long, unsigned long);
#pragma aux share_depth_steps = "" parm [ebx] [ecx] [esi] modify exact [];

#pragma aux publish_wall_depth parm [eax] [edx] [ecx] [ebx];
void publish_wall_depth(long left_side, long left_depth, long right_side, long right_depth)
{
    volatile WallRenderFrame frame;
    unsigned long divisor;
    frame_address(&frame);
    frame.left_side = left_side;
    frame.left_depth = left_depth;
    frame.right_side = right_side;
    frame.right_depth = right_depth;
    wall_first_side = in_eax(frame.left_side);
    wall_first_depth = in_eax(frame.left_depth);
    wall_last_side = in_eax(frame.right_side);
    right_depth = in_eax(frame.right_depth);
    divisor = in_ebx(left_clip_depth);
    wall_last_depth = right_depth;
    divide_inputs(right_depth, 0, divisor);
}

#pragma aux wall_projection_numerator parm [ebx];
void wall_projection_numerator(unsigned long divisor)
{
    unsigned long low, high;
    low = in_eax(projection);
    high = in_edx(low);
    high = in_edx((long)high >> 13);
    low = in_eax(low << 19);
    divide_inputs(low, high, divisor);
}

#pragma aux stage_first_depth_result parm [eax];
void stage_first_depth_result(unsigned long scale)
{
    unsigned long divisor = in_ebx(right_clip_depth);
    share_depth_steps(divisor, in_ecx(scale), in_esi(scale));
}

#pragma aux wall_depth_step parm [eax] [ecx];
void wall_depth_step(unsigned long right, unsigned long left)
{
    unsigned long columns, first, high, low;
    columns = in_ebx(right_screen);
    first = in_edi(left_screen);
    high = in_edx(right);
    columns = in_ebx(columns - first);
    high = in_edx(high - left);
    columns = in_ebx(columns + 1UL);
    low = in_eax(high);
    high = in_edx((long)high >> 31);
    divide_inputs(low, high, columns);
}

#pragma aux wall_depth_step_in_edi parm [eax] value [edi];
unsigned long wall_depth_step_in_edi(unsigned long step)
{
    return step;
}

#pragma aux wall_z_origin_inputs parm [eax] [ecx] value [eax];
unsigned long wall_z_origin_inputs(const volatile WallSprite *sprite, unsigned long offset)
{
    volatile WallRenderFrame frame;
    Word repeat;
    frame_address(&frame);
    frame.sprite = sprite;
    frame.y_offset = offset;
    sprite = (const volatile WallSprite *)in_eax((unsigned long)frame.sprite);
    repeat.raw = in_edx(0);
    repeat.bytes[0] = sprite->y_repeat;
    offset = in_eax(frame.y_offset);
    return offset * repeat.raw;
}

#pragma aux wall_origin_sprite_in_ebp parm [eax] value [ebp];
const volatile WallSprite *wall_origin_sprite_in_ebp(const volatile WallSprite *sprite)
{
    volatile WallRenderFrame frame;
    frame_address(&frame);
    frame.sprite = sprite;
    return frame.sprite;
}

#pragma aux wall_origin_z_in_ebp value [ebp];
long wall_origin_z_in_ebp(void)
{
    const volatile WallSprite *sprite = (const volatile WallSprite *)from_ebp();
    return sprite->z;
}

#pragma aux wall_z_units parm [eax] value [eax];
unsigned long wall_z_units(unsigned long z)
{
    return z << 2;
}

#pragma aux wall_subtract_z_offset parm [eax] value [ebp];
unsigned long wall_subtract_z_offset(unsigned long offset)
{
    return from_ebp() - offset;
}

#pragma aux wall_normal_z_scale parm [eax] [ecx];
void wall_normal_z_scale(unsigned long scale, unsigned long bottom)
{
    volatile WallRenderFrame frame;
    unsigned long z;
    frame_address(&frame);
    frame.bottom = bottom;
    bottom = in_ecx(frame.bottom);
    scale = in_edx(scale);
    raster_y_scale = in_eax(scale);
    z = in_eax(view_z);
    z = in_eax(z - bottom);
    z = in_eax(z * scale);
    raster_z_delta = in_eax(z << 8);
}

#pragma aux wall_flipped_z_scale parm [edx];
void wall_flipped_z_scale(unsigned long scale)
{
    unsigned long z;
    scale = in_eax(scale);
    raster_y_scale = in_eax(0UL - scale);
    z = in_eax(view_z);
    scale = in_edx(raster_y_scale);
    z = in_eax(z - from_ebp());
    z = in_eax(z * scale);
    raster_z_delta = in_eax(z << 8);
}
