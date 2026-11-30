/* Assemble the four projected floor-sprite corners around the pivot. */
typedef unsigned long Word;
typedef struct {
    unsigned char before_repeat[0x14];
    unsigned char x_repeat, y_repeat;
} FloorSprite;

typedef struct {
    unsigned char pad0[0x1c];
    Word horizontal;
    unsigned char pad1[0x40];
    Word tile_width;
    unsigned char pad2[8];
    const volatile FloorSprite *sprite;
    unsigned char pad3[0x10];
    long sine;
    unsigned char pad4[0xc];
    long cosine;
    unsigned char pad5[8];
    Word tile_height;
} FloorQuadFrame;

extern volatile Word floor_depth[], floor_side[], floor_eye_height[];
extern const volatile Word globalposz, floor_z_scale;
extern void use_frame(volatile FloorQuadFrame *);
#pragma aux use_frame = "" parm [edi] modify exact [];
extern Word in_eax(Word), in_ebx(Word), in_ecx(Word), in_edx(Word), in_esi(Word), in_edi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned char in_al(unsigned char), in_cl(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux in_cl = "" parm [cl] value [cl] modify exact [];

#pragma aux quad_x_repeat parm [edx] value [eax];
Word quad_x_repeat(const volatile FloorSprite *sprite)
{
    in_eax(0);
    return in_al(sprite->x_repeat);
}

#pragma aux quad_x_extent parm [eax] [edx] value [edx];
Word quad_x_extent(Word repeat, Word tile_width)
{
    volatile FloorQuadFrame frame;
    use_frame(&frame);
    frame.tile_width = tile_width;
    tile_width = in_edx(frame.tile_width);
    return repeat * tile_width;
}

#pragma aux quad_y_repeat parm [eax] value [ecx];
Word quad_y_repeat(const volatile FloorSprite *sprite)
{
    in_ecx(0);
    return in_cl(sprite->y_repeat);
}

#pragma aux stash_quad_x_extent parm [edx];
void stash_quad_x_extent(Word width)
{
    volatile FloorQuadFrame frame;
    use_frame(&frame);
    frame.horizontal = width;
}

#pragma aux quad_top_edge parm [eax] [edx] [ecx];
void quad_top_edge(Word horizontal, Word height, Word repeat)
{
    volatile FloorQuadFrame frame;
    Word depth;
    use_frame(&frame);
    frame.tile_height = height;
    depth = in_edx(floor_depth[0]);
    depth = in_edx(depth - horizontal);
    height = in_esi(frame.tile_height);
    floor_depth[1] = depth;
    in_ecx(repeat * height);
}

#pragma aux quad_far_top_corner parm [eax] [ecx];
void quad_far_top_corner(Word horizontal, Word height)
{
    Word pivot = in_edx(floor_side[0]);
    horizontal = in_eax(horizontal + pivot);
    in_ebx(height);
    floor_side[1] = horizontal;
}

#pragma aux quad_stage_far_edge parm [eax] [edx];
void quad_stage_far_edge(Word dx, long sine)
{
    volatile FloorQuadFrame frame;
    use_frame(&frame);
    frame.sine = sine;
    frame.horizontal = dx;
    dx = in_edi(dx);
    in_eax(frame.sine);
    in_edi(0UL - dx);
}

extern Word far_depth_delta(void);
#pragma aux far_depth_delta = "" value [edi] modify exact [];

#pragma aux quad_finish_corners parm [eax] [edx];
void quad_finish_corners(Word horizontal, const volatile FloorSprite *sprite)
{
    volatile FloorQuadFrame frame;
    Word depth, side;
    use_frame(&frame);
    frame.sprite = sprite;
    horizontal = in_ecx(horizontal);
    depth = in_eax(floor_depth[1]);
    depth = in_eax(depth + far_depth_delta());
    horizontal = in_ecx(0UL - horizontal);
    floor_depth[2] = depth;
    side = in_eax(floor_side[1]);
    floor_side[2] = in_eax(side + horizontal);
    depth = in_eax(floor_depth[0]);
    floor_depth[3] = in_eax(depth + far_depth_delta());
    side = in_eax(floor_side[0]);
    horizontal = in_ecx(horizontal + side);
    in_eax((Word)frame.sprite);
    floor_side[3] = horizontal;
}


#pragma aux quad_sprite_ptr parm [eax] value [eax];
const volatile FloorSprite *quad_sprite_ptr(const volatile FloorSprite *sprite)
{
    volatile FloorQuadFrame frame;
    use_frame(&frame);
    frame.sprite = sprite;
    return frame.sprite;
}

#pragma aux quad_width_in_ebx parm [edx] value [ebx];
Word quad_width_in_ebx(Word width)
{
    return width;
}

#pragma aux quad_height_in_ebx parm [ecx] value [ebx];
Word quad_height_in_ebx(Word height)
{
    return height;
}

#pragma aux quad_sine parm [eax] value [eax];
long quad_sine(long sine)
{
    volatile FloorQuadFrame frame;
    use_frame(&frame);
    frame.sine = sine;
    return frame.sine;
}

#pragma aux quad_cosine parm [eax] value [eax];
long quad_cosine(long cosine)
{
    volatile FloorQuadFrame frame;
    use_frame(&frame);
    frame.cosine = cosine;
    return frame.cosine;
}
