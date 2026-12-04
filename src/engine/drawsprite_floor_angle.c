/* Stage the floor-sprite angle and its rotated texture offsets. */
typedef unsigned long Word;
typedef struct {
    unsigned char before_repeat[0x14];
    unsigned char x_repeat, y_repeat;
    unsigned char before_angle[6];
    short angle;
} FloorSprite;

typedef struct {
    unsigned char pad0[0x1c];
    Word offset_x;
    unsigned char before_angle[0x1c];
    Word angle;
    unsigned char pad1[0x20];
    long tile_width;
    unsigned char pad2[8];
    const volatile FloorSprite *sprite;
    unsigned char pad3[0x10];
    long sine;
    unsigned char pad4[0x0c];
    long cosine;
    unsigned char pad5[8];
    long tile_height;
    unsigned char pad6[0x10];
    Word y_origin;
} FloorAngleFrame;

extern const volatile short view_angle, sine_table[];
extern Word in_eax(Word), in_edx(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern void frame_address(volatile FloorAngleFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];

#pragma aux relative_floor_angle parm [edx] value [edx];
Word relative_floor_angle(const volatile FloorSprite *sprite)
{
    long world_angle = in_edx(sprite->angle);
    long camera_angle = in_eax(view_angle);
    world_angle = in_edx((Word)world_angle + 2048UL);
    return (world_angle - camera_angle) & 2047UL;
}

#pragma aux floor_quarter_turn parm [edx] value [eax];
Word floor_quarter_turn(Word relative_angle)
{
    volatile FloorAngleFrame frame;
    frame_address(&frame);
    frame.angle = relative_angle;
    return (relative_angle + 512UL) & 2047UL;
}

#pragma aux floor_read_cosine parm [eax];
void floor_read_cosine(Word angle)
{
    volatile FloorAngleFrame frame;
    frame_address(&frame);
    frame.cosine = in_eax(sine_table[angle]);
}

#pragma aux floor_read_sine parm [edx];
void floor_read_sine(Word angle)
{
    volatile FloorAngleFrame frame;
    frame_address(&frame);
    frame.sine = in_eax(sine_table[angle]);
}

extern Word x_origin_in_ebp(void);
#pragma aux x_origin_in_ebp = "" value [ebp] modify exact [];
extern Word in_ebx(Word);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];

#pragma aux prepare_floor_x_offset parm [eax] [edx] value [edx];
Word prepare_floor_x_offset(long tile_width, const volatile FloorSprite *sprite)
{
    volatile FloorAngleFrame frame;
    Word half;
    frame_address(&frame);
    frame.tile_width = tile_width;
    frame.sprite = sprite;
    half = in_eax(frame.tile_width >> 1);
    sprite = (const volatile FloorSprite *)in_ebx((Word)frame.sprite);
    return (half + x_origin_in_ebp()) * sprite->x_repeat;
}


#pragma aux quick_floor_cosine parm [eax] value [eax];
long quick_floor_cosine(Word phase)
{
    return sine_table[phase];
}

#pragma aux quick_floor_sine parm [edx] value [eax];
long quick_floor_sine(Word phase)
{
    return sine_table[phase];
}

extern Word from_ebx(void);
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux read_x_repeat value [eax];
Word read_x_repeat(void)
{
    const volatile FloorSprite *sprite = (const volatile FloorSprite *)from_ebx();
    in_eax(0);
    return in_al(sprite->x_repeat);
}

#pragma aux apply_floor_width_origin parm [eax] value [edx];
Word apply_floor_width_origin(Word half_width)
{
    return half_width + x_origin_in_ebp();
}

#pragma aux multiply_floor_width parm [edx] [eax] value [edx];
Word multiply_floor_width(Word width, Word repeat)
{
    return width * repeat;
}

extern Word in_ecx(Word);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned char in_cl(unsigned char);
#pragma aux in_cl = "" parm [cl] value [cl] modify exact [];
#pragma aux read_y_repeat value [ecx];
Word read_y_repeat(void)
{
    const volatile FloorSprite *sprite = (const volatile FloorSprite *)from_ebx();
    in_ecx(0);
    return in_cl(sprite->y_repeat);
}

#pragma aux floor_half_height parm [eax] value [eax];
long floor_half_height(long height)
{
    volatile FloorAngleFrame frame;
    frame_address(&frame);
    frame.tile_height = height;
    return frame.tile_height >> 1;
}

#pragma aux load_floor_y_origin parm [eax] value [ebp];
Word load_floor_y_origin(Word origin)
{
    volatile FloorAngleFrame frame;
    frame_address(&frame);
    frame.y_origin = origin;
    return frame.y_origin;
}

#pragma aux add_floor_height_origin parm [eax] value [eax];
Word add_floor_height_origin(Word height)
{
    return height + x_origin_in_ebp();
}

#pragma aux multiply_floor_height parm [ecx] [eax] value [ecx];
Word multiply_floor_height(Word repeat, Word height)
{
    return repeat * height;
}

extern volatile Word floor_depth[], floor_side[];
extern Word in_esi(Word), in_edi(Word);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];

#pragma aux stage_floor_pivot_depth parm [edx] [ecx] [eax] [ebx];
void stage_floor_pivot_depth(Word offset_x, Word offset_y, long cosine, long sine)
{
    volatile FloorAngleFrame frame;
    frame_address(&frame);
    frame.cosine = cosine;
    frame.sine = sine;
    in_esi(frame.cosine);
    in_ebx(offset_x);
    in_eax(frame.sine);
    in_edi(offset_y);
    frame.offset_x = offset_x;
}

#pragma aux stage_floor_pivot_side parm [eax] [ecx] [edx] [ebx];
void stage_floor_pivot_side(Word depth_offset, Word offset_y, long cosine, long sine)
{
    volatile FloorAngleFrame frame;
    Word depth, c;
    frame_address(&frame);
    frame.cosine = cosine;
    frame.sine = sine;
    frame.offset_x = cosine;
    c = in_esi(frame.cosine);
    in_edi(frame.offset_x);
    depth = in_edx(floor_depth[0]);
    in_ebx(offset_y);
    in_esi(0UL - c);
    depth = in_edx(depth + depth_offset);
    in_eax(frame.sine);
    floor_depth[0] = depth;
}

#pragma aux apply_floor_horizontal_pivot parm [eax] [edx];
void apply_floor_horizontal_pivot(Word delta, const volatile FloorSprite *sprite)
{
    volatile FloorAngleFrame frame;
    Word side;
    frame_address(&frame);
    frame.sprite = sprite;
    side = in_ebx(floor_side[0]);
    side = in_ebx(side + delta);
    in_edx((Word)frame.sprite);
    floor_side[0] = side;
}
