/* Stage the right wall-sprite frustum intersection and screen interval. */
typedef struct {
    unsigned char before_view_depths[0x24];
    unsigned long right_depth, right_side, left_depth, left_side;
    unsigned char before_denominator[8];
    unsigned long denominator;
} WallFrustumFrame;

extern volatile long viewport_width, half_view_width, left_screen, right_screen;
extern volatile long left_clip_depth, right_clip_depth;
extern void frame_address(volatile WallFrustumFrame *);
#pragma aux frame_address = "" parm [esi] modify exact [];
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
extern void right_projection_ready(unsigned long, unsigned long, unsigned long);
#pragma aux right_projection_ready = "" parm [eax] [ebx] [ecx] modify exact [];

#pragma aux enter_right_edge parm [eax] [edx] value [eax];
int enter_right_edge(long side, long depth)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.right_side = side;
    frame.right_depth = depth;
    side = in_eax(frame.right_side);
    depth = in_edx(frame.right_depth);
    return side <= depth;
}

#pragma aux test_right_edge parm [edx] [eax] value [eax];
int test_right_edge(unsigned long depth, long side)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.right_side = side;
    depth = in_eax(depth);
    side = in_ebx(frame.right_side);
    depth = in_eax(0UL - depth);
    return (long)depth <= side;
}

#pragma aux right_depth_nonzero parm [edx] value [eax];
int right_depth_nonzero(long depth)
{
    return depth != 0;
}

#pragma aux load_right_project parm [eax] [edx];
void load_right_project(long side, long depth)
{
    volatile WallFrustumFrame frame;
    unsigned long half;
    frame_address(&frame);
    frame.right_side = side;
    side = in_eax(frame.right_side);
    half = in_ebx(half_view_width);
    right_projection_ready(side, half, in_ecx(depth));
}

#pragma aux save_right_project parm [eax] [edx] value [eax];
int save_right_project(unsigned long offset, long side)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.right_side = side;
    offset = in_eax(offset + (unsigned long)half_view_width);
    offset = in_eax(offset - 1UL);
    side = in_edi(frame.right_side);
    right_screen = offset;
    return side >= 0;
}

#pragma aux increment_right_projection parm [eax] value [ebp];
unsigned long increment_right_projection(unsigned long column)
{
    return column + 1UL;
}

extern unsigned long right_column_in_ebp(void);
#pragma aux right_column_in_ebp = "" value [ebp] modify exact [];
void save_right_column_in_ebp(void)
{
    right_screen = right_column_in_ebp();
}

int check_right_clamp(void)
{
    long column = in_eax(right_screen);
    long width = in_edx(viewport_width);
    return column < width;
}

#pragma aux clamp_right_column parm [edx];
void clamp_right_column(unsigned long width)
{
    right_screen = in_eax(width - 1UL);
}

#pragma aux remember_right_depth parm [eax];
void remember_right_depth(long depth)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.right_depth = depth;
    right_clip_depth = in_eax(frame.right_depth);
}

#pragma aux test_opposite_side parm [eax] [edx] value [eax];
int test_opposite_side(long side, long depth)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.left_side = side;
    frame.left_depth = depth;
    side = in_eax(frame.left_side);
    depth = in_ebx(frame.left_depth);
    return side <= depth;
}

#pragma aux right_edge_denominator parm [eax] [edx] [ebx] [ecx] value [eax];
int right_edge_denominator(unsigned long right_side, unsigned long right_depth,
                           unsigned long left_depth, unsigned long left_side)
{
    volatile WallFrustumFrame frame;
    unsigned long width;
    frame_address(&frame);
    frame.left_side = left_side;
    frame.right_side = right_side;
    width = in_eax(viewport_width);
    width = in_eax(width - 1UL);
    left_side = in_ecx(frame.left_side);
    right_screen = width;
    right_side = in_eax(frame.right_side);
    right_side = in_eax(right_side - left_side);
    right_side = in_eax(right_side + left_depth);
    right_side = in_eax(right_side - right_depth);
    frame.denominator = right_side;
    return right_side != 0;
}

#pragma aux right_edge_inputs parm [edx] [ebx] [ecx] [eax];
void right_edge_inputs(unsigned long right, unsigned long left, unsigned long left_side, unsigned long denominator)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.left_depth = left;
    frame.denominator = denominator;
    right = in_eax(right);
    left = in_ebx(left - left_side);
    left_side = in_edx(frame.left_depth);
    denominator = in_ecx(frame.denominator);
    right_projection_ready(right - left_side, left, denominator);
}

#pragma aux save_right_edge parm [eax] [edx];
void save_right_edge(unsigned long quotient, unsigned long depth)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.left_depth = depth;
    depth = in_edx(frame.left_depth);
    right_clip_depth = in_edx(depth + quotient);
}

int far_enough_left(void)
{
    return left_clip_depth >= 256;
}
int far_enough_right(void)
{
    return right_clip_depth >= 256;
}
int visible_wall_width(void)
{
    return (long)in_eax(left_screen) <= right_screen;
}
