/* Stage the fixed-point wall-sprite interpolation and reciprocal inputs. */
typedef struct {
    unsigned char before_texture[0x20];
    unsigned long numerator;
    unsigned long right_depth, right_side, left_depth, left_side;
    unsigned char before_column_end[4];
    unsigned long end_column;
    unsigned char before_width[0x24];
    unsigned long tile_width;
    unsigned char before_increments[0x50];
    unsigned long width_step, depth_step;
} WallInterpolateFrame;

extern volatile long viewport_width, half_view_width, left_screen, right_screen;
typedef union {
    long integer;
    float real;
} ReciprocalValue;

extern volatile ReciprocalValue reciprocal_argument;
extern void frame_address(volatile WallInterpolateFrame *);
#pragma aux frame_address = "" parm [edx] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long in_edi(unsigned long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long in_esi(unsigned long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned long scratch_edi(void);
#pragma aux scratch_edi = "" value [edi] modify exact [];
extern void product_inputs(unsigned long, unsigned long);
#pragma aux product_inputs = "" parm [eax] [ebx] modify exact [];
extern void side_inputs(unsigned long, unsigned long, unsigned long);
#pragma aux side_inputs = "" parm [eax] [ebx] [edi] modify exact [];
extern unsigned long left_depth_in_ebx(void);
#pragma aux left_depth_in_ebx = "" value [ebx] modify exact [];

#pragma aux initial_wall_interpolation parm [eax] [ebx];
void initial_wall_interpolation(long width, long depth)
{
    volatile WallInterpolateFrame frame;
    frame_address(&frame);
    frame.tile_width = width;
    frame.left_depth = depth;
    width = in_ebx(frame.tile_width);
    depth = in_eax(frame.left_depth);
    product_inputs(depth, width);
}

#pragma aux project_wall_left_side parm [eax] [ebx];
void project_wall_left_side(unsigned long width_step, unsigned long left_side)
{
    volatile WallInterpolateFrame frame;
    unsigned long width;
    frame_address(&frame);
    frame.left_side = left_side;
    width = in_ebx(viewport_width);
    frame.width_step = width_step;
    width_step = in_edi(width_step);
    left_side = in_eax(frame.left_side);
    side_inputs(left_side, width, width_step);
}

#pragma aux half_width_in_ebp value [ebp];
long half_width_in_ebp(void)
{
    return half_view_width;
}

extern unsigned long half_width_from_ebp(void);
#pragma aux half_width_from_ebp = "" value [ebp] modify exact [];
extern void texture_projection_inputs(unsigned long, unsigned long, unsigned long);
#pragma aux texture_projection_inputs = "" parm [eax] [ebx] [ecx] modify exact [];

#pragma aux wall_left_column_delta parm [eax] [edx];
void wall_left_column_delta(unsigned long scaled_side, unsigned long left_depth)
{
    volatile WallInterpolateFrame frame;
    unsigned long x;
    frame_address(&frame);
    frame.left_depth = left_depth;
    scaled_side = in_ecx(scaled_side);
    x = in_eax(left_screen);
    left_depth = in_ebx(frame.left_depth);
    texture_projection_inputs(x - half_width_from_ebp(), left_depth, scaled_side);
}

extern void side_difference_ready(unsigned long, unsigned long, unsigned long);
#pragma aux side_difference_ready = "" parm [ecx] [eax] [edi] modify exact [];

#pragma aux wall_numerator_and_depth parm [eax] [ecx] [edx] [ebx];
void wall_numerator_and_depth(unsigned long x_offset, unsigned long side, unsigned long width, unsigned long right)
{
    volatile WallInterpolateFrame frame;
    unsigned long delta, negative_step;
    frame_address(&frame);
    frame.tile_width = width;
    frame.right_depth = right;
    delta = in_ecx(side - x_offset);
    delta = in_ecx(delta * frame.tile_width);
    negative_step = in_edi(0UL - scratch_edi());
    right = in_eax(frame.right_depth);
    delta = in_ecx((long)delta >> 3);
    right = in_eax(right - left_depth_in_ebx());
    frame.numerator = delta;
    right = in_eax((long)right >> 8);
    side_difference_ready(delta, right, negative_step);
}

#pragma aux wall_steps_and_side_delta parm [eax] [edx] [ecx] [edi];
void wall_steps_and_side_delta(unsigned long depth_step, unsigned long right,
                               unsigned long left, unsigned long width_step)
{
    volatile WallInterpolateFrame frame;
    unsigned long width;
    frame_address(&frame);
    frame.right_side = right;
    frame.left_side = left;
    right = in_ecx(frame.right_side);
    frame.depth_step = depth_step;
    left = in_eax(frame.left_side);
    width = in_ebx(viewport_width);
    left = in_eax(left - right);
    frame.width_step = width_step;
    product_inputs(left, width);
}

#pragma aux second_left_column_delta parm [eax] [edx];
void second_left_column_delta(unsigned long scaled_side, unsigned long depth_step)
{
    volatile WallInterpolateFrame frame;
    unsigned long half, x;
    frame_address(&frame);
    frame.depth_step = depth_step;
    half = in_esi(half_view_width);
    scaled_side = in_edi(scaled_side);
    x = in_eax(left_screen);
    depth_step = in_ebx(frame.depth_step);
    side_inputs(x - half, depth_step, scaled_side);
}

#pragma aux publish_reciprocal parm [eax];
void publish_reciprocal(unsigned long delta)
{
    volatile WallInterpolateFrame frame;
    unsigned long denominator, end;
    frame_address(&frame);
    denominator = in_edi(scratch_edi() + delta);
    end = in_eax(right_screen);
    end = in_eax(end + 3UL);
    frame.end_column = end;
    reciprocal_argument.integer = in_eax(denominator);
}


#pragma aux subtract_wall_delta parm [ecx] [eax] value [ecx];
unsigned long subtract_wall_delta(unsigned long scaled_side, unsigned long x_offset)
{
    return scaled_side - x_offset;
}

#pragma aux store_reciprocal parm [eax];
void store_reciprocal(long denominator)
{
    reciprocal_argument.integer = denominator;
}

/* The linked ADD between the load and store supplies carry for the sign mask. */
void convert_reciprocal(void)
{
    reciprocal_argument.real = (float)reciprocal_argument.integer;
}

#pragma aux reciprocal_sign_shift parm [eax] value [eax];
unsigned long reciprocal_sign_shift(unsigned long bits)
{
    return bits * 2UL;
}

extern const volatile long wall_reciprocal_table[];
extern void reciprocal_lookup_ready(unsigned long, unsigned long);
#pragma aux reciprocal_lookup_ready = "" parm [eax] [ecx] modify exact [];

void lookup_wall_reciprocal(void)
{
    unsigned long bits, exponent;
    bits = in_eax(reciprocal_argument.integer);
    exponent = in_ecx(bits);
    bits = in_eax(bits & 0x7ff000UL);
    bits = in_eax(bits >> 10);
    exponent = in_ecx(exponent - 0x3f800000UL);
    exponent = in_ecx(exponent >> 23);
    bits = in_eax(*(const volatile long *)((const volatile unsigned char *)wall_reciprocal_table + bits));
    reciprocal_lookup_ready(bits, exponent);
}

#pragma aux reciprocal_sign_and_numerator parm [eax] [ebx] [edx];
void reciprocal_sign_and_numerator(unsigned long reciprocal, unsigned long sign, unsigned long numerator)
{
    volatile WallInterpolateFrame frame;
    frame_address(&frame);
    frame.numerator = numerator;
    reciprocal = in_eax(reciprocal ^ sign);
    reciprocal = in_ebx(reciprocal);
    numerator = in_eax(frame.numerator);
    product_inputs(numerator, reciprocal);
}

#pragma aux wall_reciprocal_shift parm [eax] [ecx] value [eax];
/* The placed SAR uses the x86 low-five-bit count and leaves ECX intact. */
long wall_reciprocal_shift(long coefficient, unsigned long exponent)
{
    return coefficient >> (exponent & 31UL);
}
