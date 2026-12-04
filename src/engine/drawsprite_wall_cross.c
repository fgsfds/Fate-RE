/* Test segment crossings and clip the wall sprite at the projected intersection.
 * Selected instructions run within the existing drawsprite stack frame.
 * The intervening wide multiply and divide operations keep their original assembly.
 */
typedef unsigned long Word;
typedef struct {
    unsigned char pad_entry[4];
    Word interpolated_y;
    unsigned char pad0[0x1c];
    Word y2, x2, y1, x1, side;
    unsigned char pad1[8];
    long last_column, first_column;
    unsigned char pad_columns[8];
    Word last_y, last_x, first_y, first_x;
    unsigned char pad2[0x0c];
    const volatile Word *sprite;
    Word partial;
} WallSegmentFrame;

/* These declarations pin live handoff registers without emitting instructions. */
extern Word in_eax(Word), in_ebx(Word), in_ecx(Word), in_edi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern Word live_ebp(void);
#pragma aux live_ebp = "" value [ebp] modify exact [];
extern void use_frame(volatile WallSegmentFrame *);
#pragma aux use_frame = "" parm [eax] modify exact [];
extern void use_frame_edi(volatile WallSegmentFrame *);
#pragma aux use_frame_edi = "" parm [edi] modify exact [];
extern void keep_first_terms(Word, Word, Word);
#pragma aux keep_first_terms = "" parm [edi] [ebx] [ecx] modify exact [];

#pragma aux segment_first_terms parm [ebx] [ecx] [edi];
void segment_first_terms(Word last_x, Word wall_y, Word first_y)
{
    Word delta_x = in_ebx(last_x - live_ebp());
    Word delta_y = in_ecx(wall_y - first_y);
    keep_first_terms(delta_x * delta_y, delta_x, delta_y);
}

#pragma aux stage_segment_first_pair parm [ebx] [edx] value [ebx];
Word stage_segment_first_pair(Word last_x, Word first_x)
{
    volatile WallSegmentFrame frame;
    use_frame_edi(&frame);
    frame.last_x = last_x;
    frame.first_x = first_x;
    last_x = in_ebx(frame.last_x);
    return last_x + frame.first_x;
}

#pragma aux stage_segment_first_x parm [eax] value [ebp];
Word stage_segment_first_x(Word first_x)
{
    volatile WallSegmentFrame frame;
    use_frame_edi(&frame);
    frame.first_x = first_x;
    return frame.first_x;
}

#pragma aux stage_first_wall_y parm [ecx] [edi] value [ecx];
Word stage_first_wall_y(Word wall_y, Word first_y)
{
    volatile WallSegmentFrame frame;
    use_frame(&frame);
    frame.y1 = wall_y;
    frame.first_y = first_y;
    wall_y = in_ecx(frame.y1);
    first_y = in_edi(frame.first_y);
    return wall_y - first_y;
}

#pragma aux stage_sprite_vertical_delta parm [ecx] [edx] value [ecx];
Word stage_sprite_vertical_delta(Word last_y, Word first_y)
{
    volatile WallSegmentFrame frame;
    use_frame_edi(&frame);
    frame.first_y = first_y;
    frame.last_y = last_y;
    last_y = in_ecx(frame.last_y);
    return last_y - live_ebp();
}

#pragma aux stage_sprite_first_y parm [eax] value [ebp];
Word stage_sprite_first_y(Word first_y)
{
    volatile WallSegmentFrame frame;
    use_frame_edi(&frame);
    frame.first_y = first_y;
    return frame.first_y;
}

#pragma aux stage_wall_determinant parm [edi] [edx] [ecx] value [edi];
Word stage_wall_determinant(Word partial, Word first_x, Word delta_y)
{
    volatile WallSegmentFrame frame;
    use_frame(&frame);
    frame.x1 = first_x;
    frame.partial = partial;
    first_x = in_edi(frame.x1);
    return (first_x - live_ebp()) * delta_y;
}

#pragma aux finish_first_wall_side parm [edi] [eax] [edx] value [edi];
Word finish_first_wall_side(Word product, Word partial, Word second_y)
{
    volatile WallSegmentFrame frame;
    use_frame(&frame);
    frame.partial = partial;
    frame.y2 = second_y;
    {
        Word side = live_ebp() - product;
        second_y = in_edi(frame.y2);
        frame.side = side;
    }
    return second_y;
}

#pragma aux finish_wall_y_product parm [edi] [eax] [ebx] value [ebx];
Word finish_wall_y_product(Word point, Word start, Word delta)
{
    volatile WallSegmentFrame frame;
    use_frame_edi(&frame);
    frame.first_y = start;
    point = in_edi(point - frame.first_y);
    return delta * point;
}

#pragma aux finish_wall_x_product parm [edi] [ecx] value [ecx];
Word finish_wall_x_product(Word point, Word delta)
{
    point = in_edi(point - live_ebp());
    return delta * point;
}

#pragma aux sum_segment_sides parm [eax] value [ebp];
Word sum_segment_sides(Word side)
{
    volatile WallSegmentFrame frame;
    use_frame_edi(&frame);
    frame.side = side;
    return 0UL - (live_ebp() + frame.side);
}

#pragma aux segment_near_sentinel value [ebp];
Word segment_near_sentinel(void)
{
    return 0x80000001UL;
}

#pragma aux segment_far_sentinel value [ebp];
Word segment_far_sentinel(void)
{
    return 0x7fffffffUL;
}

extern Word in_edx(Word);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern void use_frame_esi(volatile WallSegmentFrame *);
#pragma aux use_frame_esi = "" parm [esi] modify exact [];

#pragma aux stage_sprite_y_pair parm [eax] [edx] value [ebp];
Word stage_sprite_y_pair(Word first_y, Word last_y)
{
    volatile WallSegmentFrame frame;
    Word low;
    use_frame_edi(&frame);
    frame.first_y = first_y;
    frame.last_y = last_y;
    low = frame.first_y;
    in_ecx(frame.last_y);
    return low;
}

#pragma aux stage_second_wall_x parm [eax] value [edi];
Word stage_second_wall_x(Word x)
{
    volatile WallSegmentFrame frame;
    use_frame(&frame);
    frame.x2 = x;
    return frame.x2;
}

#pragma aux stored_wall_x_delta parm [edi] [eax] [ecx] value [edi];
Word stored_wall_x_delta(Word x, Word first_x, Word sprite_dy)
{
    volatile WallSegmentFrame frame;
    use_frame_esi(&frame);
    frame.first_x = first_x;
    x = in_edi(x - frame.first_x);
    return x * sprite_dy;
}

#pragma aux stored_wall_y_delta parm [edi] [eax] [ebx] value [ebx];
Word stored_wall_y_delta(Word y, Word first_y, Word sprite_dx)
{
    volatile WallSegmentFrame frame;
    use_frame_esi(&frame);
    frame.first_y = first_y;
    y = in_edi(y - frame.first_y);
    return sprite_dx * y;
}

#pragma aux compare_segment_sides parm [ebx] [ecx] [eax];
int compare_segment_sides(Word wall_product, Word sprite_product, Word first_side)
{
    volatile WallSegmentFrame frame;
    Word other_side;
    use_frame_edi(&frame);
    frame.side = first_side;
    other_side = wall_product;
    first_side = in_ebx(frame.side);
    return (long)(in_ebx(first_side ^ (other_side - sprite_product))) >= 0;
}

#pragma aux move_wall_product parm [ebx] value [ebp];
Word move_wall_product(Word product)
{
    return product;
}

#pragma aux wall_endpoint_delta parm [ecx] value [ebp];
Word wall_endpoint_delta(Word sprite_product)
{
    return live_ebp() - sprite_product;
}

#pragma aux segment_sides_share_sign parm [ebx] value [eax];
int segment_sides_share_sign(Word first_side)
{
    return (long)in_ebx(first_side ^ live_ebp()) >= 0;
}

#pragma aux first_wall_side_partial parm [eax] value [ebp];
Word first_wall_side_partial(Word partial)
{
    volatile WallSegmentFrame frame;
    use_frame_edi(&frame);
    frame.partial = partial;
    return frame.partial;
}

#pragma aux finish_wall_side_difference parm [edi] value [ebp];
Word finish_wall_side_difference(Word product)
{
    return live_ebp() - product;
}

extern const volatile short wall_nextsector[];
extern const volatile Word globalposx, globalposy;
extern const volatile Word half_view_width;
extern Word dy_in_esi(void);
#pragma aux dy_in_esi = "" value [esi] modify exact [];
extern Word base_x_in_edi(void);
#pragma aux base_x_in_edi = "" value [edi] modify exact [];
extern short in_ax(short);
#pragma aux in_ax = "" parm [ax] value [ax] modify exact [];
extern void keep_compare_terms(Word, Word);
#pragma aux keep_compare_terms = "" parm [ecx] [ebx] modify exact [];

#pragma aux sprite_origin_wall_x_term parm [eax] [ecx] [edx];
void sprite_origin_wall_x_term(const volatile Word *sprite, Word wall_y, Word wall_dx)
{
    volatile WallSegmentFrame frame;
    Word y;
    use_frame_edi(&frame);
    frame.sprite = sprite;
    frame.y1 = wall_y;
    sprite = (const volatile Word *)in_ebx((Word)frame.sprite);
    wall_y = in_ecx(frame.y1);
    y = in_ebx(sprite[1]);
    y = in_ebx(y - wall_y);
    keep_compare_terms(wall_dx * y, y);
}

#pragma aux sprite_origin_wall_y_term parm [eax] [edx] [ecx];
int sprite_origin_wall_y_term(const volatile Word *sprite, Word wall_x, Word x_term)
{
    volatile WallSegmentFrame frame;
    Word x;
    use_frame_esi(&frame);
    frame.sprite = sprite;
    frame.x1 = wall_x;
    sprite = (const volatile Word *)in_ebx((Word)frame.sprite);
    wall_x = in_edi(frame.x1);
    x = in_ebx(sprite[0]);
    x = in_ebx(x - wall_x);
    return x_term == in_ebx(x * dy_in_esi());
}

#pragma aux sprite_is_across_wall parm [eax] [edx] value [eax];
int sprite_is_across_wall(Word wall_offset, const volatile Word *sprite)
{
    volatile WallSegmentFrame frame;
    const volatile unsigned char *wall_data = (const volatile unsigned char *)wall_nextsector;
    short sector;
    use_frame_edi(&frame);
    frame.sprite = sprite;
    sprite = (const volatile Word *)in_edx((Word)frame.sprite);
    sector = in_ax(*(const volatile short *)(wall_data + wall_offset));
    return sector == ((const volatile short *)sprite)[12];
}

extern void retain_x_offset(Word, Word);
#pragma aux retain_x_offset = "" parm [eax] [ebx] modify exact [];

void wall_intersection_offset_x(void)
{
    Word camera_x = in_ebx(globalposx);
    Word wall_x = in_eax(base_x_in_edi());
    retain_x_offset(wall_x - camera_x, camera_x);
}

#pragma aux wall_intersection_offset_y parm [eax] value [eax];
Word wall_intersection_offset_y(Word wall_y)
{
    volatile WallSegmentFrame frame;
    Word camera_y;
    use_frame_edi(&frame);
    frame.y1 = wall_y;
    camera_y = in_ecx(globalposy);
    wall_y = in_eax(frame.y1);
    return wall_y - camera_y;
}

#pragma aux preserve_intersection_remainder parm [eax] value [ebp];
Word preserve_intersection_remainder(Word quotient)
{
    return live_ebp() + quotient;
}

#pragma aux clip_width_bias parm [eax] value [ebp];
Word clip_width_bias(Word projected)
{
    return (Word)half_view_width + projected;
}

extern const volatile Word view_ray_x, view_ray_y;
extern void retain_projection_xy(Word, Word);
#pragma aux retain_projection_xy = "" parm [eax] [esi] modify exact [];
extern void retain_projection_factors(Word, Word);
#pragma aux retain_projection_factors = "" parm [ebx] [edi] modify exact [];

#pragma aux stage_wall_sides parm [eax] value [edi];
Word stage_wall_sides(Word side)
{
    volatile WallSegmentFrame frame;
    use_frame(&frame);
    frame.side = side;
    return frame.side;
}

#pragma aux wall_side_denominator parm [edi] value [edi];
Word wall_side_denominator(Word first_side)
{
    return first_side - live_ebp();
}

#pragma aux store_relative_component parm [eax];
void store_relative_component(Word component)
{
    volatile WallSegmentFrame frame;
    use_frame_edi(&frame);
    frame.partial = component;
}

#pragma aux prepare_x_division parm [edi] [edx] value [eax];
Word prepare_x_division(Word denominator, Word component)
{
    in_ecx(denominator);
    return component;
}

#pragma aux prepare_y_division parm [edi] [esi] value [eax];
Word prepare_y_division(Word denominator, Word component)
{
    in_ecx(denominator);
    return component;
}

#pragma aux prepare_y_projection parm [eax] [edx] value [edx];
Word prepare_y_projection(Word interpolation, Word relative_y)
{
    volatile WallSegmentFrame frame;
    use_frame_esi(&frame);
    frame.partial = relative_y;
    relative_y = in_edx(frame.partial);
    retain_projection_factors(in_ebx(view_ray_x), in_edi(view_ray_y));
    return relative_y + interpolation;
}

#pragma aux stage_projection_xy parm [edx] [ebx];
void stage_projection_xy(Word y, Word x)
{
    volatile WallSegmentFrame frame;
    use_frame_edi(&frame);
    in_eax(x);
    retain_projection_xy(live_ebp(), y);
    frame.interpolated_y = y;
}

#pragma aux stage_projected_column parm [eax];
int stage_projected_column(Word column)
{
    in_ecx(column);
    return (long)in_eax(column) >= 0;
}

#pragma aux increment_clipping_column value [ebp];
Word increment_clipping_column(void)
{
    return live_ebp() + 1;
}

#pragma aux clipping_side_switch parm [eax];
int clipping_side_switch(Word side)
{
    volatile WallSegmentFrame frame;
    use_frame_edi(&frame);
    frame.side = side;
    return (long)frame.side < 0;
}

#pragma aux clamp_first_intersection parm [eax];
void clamp_first_intersection(long original_first)
{
    volatile WallSegmentFrame frame;
    long column = (long)live_ebp();
    use_frame_edi(&frame);
    frame.first_column = original_first;
    if (column > frame.first_column)
        frame.first_column = column;
}

#pragma aux clamp_last_intersection parm [eax];
void clamp_last_intersection(long original_last)
{
    volatile WallSegmentFrame frame;
    long column = (long)live_ebp();
    use_frame_edi(&frame);
    frame.last_column = original_last;
    if (column < frame.last_column)
        frame.last_column = column;
}

#pragma aux test_horizontal_projection parm [esi];
int test_horizontal_projection(Word projection)
{
    return (long)projection >= 0;
}

#pragma aux read_interpolated_y parm [eax] value [eax];
Word read_interpolated_y(Word y)
{
    volatile WallSegmentFrame frame;
    use_frame_edi(&frame);
    frame.interpolated_y = y;
    return frame.interpolated_y;
}

extern void retain_side_projection(Word, Word);
#pragma aux retain_side_projection = "" parm [edi] [esi] modify exact [];

void load_side_projection(void)
{
    Word sine = in_edi(view_ray_y);
    retain_side_projection(sine, live_ebp());
    in_ebx(view_ray_x);
}

#pragma aux negate_wall_projection parm [esi] value [esi];
Word negate_wall_projection(Word x)
{
    return 0UL - x;
}

extern Word in_esi(Word);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];

#pragma aux load_projection_half_width parm [eax];
void load_projection_half_width(Word projected)
{
    in_ebx(half_view_width);
    in_esi(projected);
}
