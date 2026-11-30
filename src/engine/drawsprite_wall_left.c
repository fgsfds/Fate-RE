/* Select and stage the left-hand wall-sprite frustum intersection. */
typedef struct {
    unsigned char before_view_depths[0x24];
    unsigned long right_depth, right_side, left_depth, left_side;
    unsigned char before_denominator[8];
    unsigned long denominator;
} WallFrustumFrame;

extern volatile long half_view_width, viewport_width, left_screen, left_clip_depth;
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
extern unsigned long side_in_ebp(void);
#pragma aux side_in_ebp = "" value [ebp] modify exact [];

#pragma aux frustum_left_side parm [eax] value [ebp];
unsigned long frustum_left_side(unsigned long side)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.left_side = side;
    return frame.left_side;
}

#pragma aux frustum_left_edge parm [eax] value [eax];
int frustum_left_edge(unsigned long depth)
{
    volatile WallFrustumFrame frame;
    unsigned long edge;
    frame_address(&frame);
    frame.left_depth = depth;
    edge = in_eax(frame.left_depth);
    edge = in_eax(0UL - edge);
    return (long)edge <= (long)side_in_ebp();
}

#pragma aux frustum_left_inside parm [eax] value [eax];
int frustum_left_inside(unsigned long depth)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.left_depth = depth;
    depth = in_ebx(frame.left_depth);
    return (long)side_in_ebp() <= (long)depth && depth != 0;
}

extern void left_project_inputs(unsigned long, unsigned long, unsigned long);
#pragma aux left_project_inputs = "" parm [eax] [ebx] [ecx] modify exact [];

#pragma aux frustum_left_project parm [eax];
void frustum_left_project(long depth)
{
    volatile WallFrustumFrame frame;
    unsigned long width;
    frame_address(&frame);
    frame.left_depth = depth;
    depth = in_ecx(frame.left_depth);
    width = in_ebx(half_view_width);
    left_project_inputs(side_in_ebp(), width, depth);
}

#pragma aux save_left_projection parm [eax] value [eax];
int save_left_projection(unsigned long point)
{
    unsigned long center = in_edx(half_view_width);
    point = in_eax(point + center);
    left_screen = point;
    return (long)side_in_ebp() >= 0;
}

#pragma aux increment_left_projection parm [eax];
void increment_left_projection(unsigned long point)
{
    left_screen = in_edi(point + 1UL);
}

#pragma aux read_left_projection_width value [ebp];
long read_left_projection_width(void)
{
    return viewport_width;
}

#pragma aux left_projection_outside value [eax];
int left_projection_outside(void)
{
    return (long)in_eax(left_screen) >= (long)side_in_ebp();
}

void clamp_left_projection(void)
{
    left_screen = in_eax(side_in_ebp() - 1UL);
}

#pragma aux remember_projected_depth parm [eax];
void remember_projected_depth(long depth)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.left_depth = depth;
    left_clip_depth = in_eax(frame.left_depth);
}

#pragma aux frustum_other_edge parm [eax] [edx] value [eax];
int frustum_other_edge(unsigned long depth, unsigned long side)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.right_depth = depth;
    frame.right_side = side;
    depth = in_eax(frame.right_depth);
    side = in_edx(frame.right_side);
    depth = in_eax(0UL - depth);
    return (long)depth <= (long)side;
}

#pragma aux set_left_intersection parm [eax] [ecx] [edx] value [eax];
int set_left_intersection(unsigned long left, unsigned long right, unsigned long right_side)
{
    volatile WallFrustumFrame frame;
    unsigned long zero, denominator;
    frame_address(&frame);
    frame.left_depth = left;
    frame.right_depth = right;
    left = in_eax(frame.left_depth);
    right = in_ecx(frame.right_depth);
    denominator = in_eax(left - right);
    zero = in_ebx(0);
    denominator = in_eax(denominator + side_in_ebp());
    left_screen = zero;
    denominator = in_eax(denominator - right_side);
    frame.denominator = denominator;
    return denominator != 0;
}

#pragma aux left_intersection_inputs parm [eax] [ecx] [edx];
void left_intersection_inputs(unsigned long left, unsigned long right, unsigned long denominator)
{
    volatile WallFrustumFrame frame;
    unsigned long x, d;
    frame_address(&frame);
    frame.left_depth = left;
    frame.denominator = denominator;
    left = in_eax(frame.left_depth);
    x = in_edx(frame.left_depth);
    d = in_ebx(left + side_in_ebp());
    right = in_eax(right);
    denominator = in_ecx(frame.denominator);
    left_project_inputs(right - x, d, denominator);
}

#pragma aux save_left_intersection parm [eax] [edx];
void save_left_intersection(unsigned long scale, unsigned long left)
{
    volatile WallFrustumFrame frame;
    frame_address(&frame);
    frame.left_depth = left;
    left = in_edx(frame.left_depth);
    left_clip_depth = in_edx(left + scale);
}
