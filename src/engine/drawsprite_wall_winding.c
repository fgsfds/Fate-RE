/* Restore world-space endpoints and normalize wall-sprite winding. */
typedef struct {
    unsigned char before_projection[0x24];
    unsigned long right_depth, right_side, left_depth, left_side;
    unsigned char before_scratch[8];
    unsigned long temporary;
    unsigned char before_world[0x10];
    unsigned long last_y, last_x, first_y, first_x;
    unsigned long tile_width, flags;
    unsigned char before_swapped[0x5c];
    unsigned char swapped;
} WallWindingFrame;

typedef union {
    unsigned long raw;
    unsigned char bytes[4];
} RegisterWord;

extern volatile long view_x, view_y;
extern void frame_address(volatile WallWindingFrame *);
#pragma aux frame_address = "" parm [ecx] modify exact [];
extern void swap_frame_address(volatile WallWindingFrame *);
#pragma aux swap_frame_address = "" parm [esi] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long in_edi(unsigned long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long in_esi(unsigned long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned long side_in_ebp(void);
#pragma aux side_in_ebp = "" value [ebp] modify exact [];
extern unsigned long side_in_ecx(void);
#pragma aux side_in_ecx = "" value [ecx] modify exact [];
extern unsigned char in_bh(unsigned char);
#pragma aux in_bh = "" parm [bh] value [bh] modify exact [];
extern unsigned char swapped_in_dh(void);
#pragma aux swapped_in_dh = "" value [dh] modify exact [];

extern void world_inputs(unsigned long, unsigned long, unsigned long);
#pragma aux world_inputs = "" parm [edx] [ebx] [esi] modify exact [];
extern void position_inputs(unsigned long, unsigned long);
#pragma aux position_inputs = "" parm [ebx] [esi] modify exact [];
extern void facing_inputs(unsigned long, unsigned long, unsigned long);
#pragma aux facing_inputs = "" parm [eax] [esi] [edi] modify exact [];

#pragma aux load_wall_endpoints parm [eax] [edx] [ebx];
void load_wall_endpoints(unsigned long first_x, unsigned long first_y, unsigned long last_x)
{
    volatile WallWindingFrame frame;
    unsigned long x, y, end;
    frame_address(&frame);
    frame.first_x = first_x;
    frame.first_y = first_y;
    frame.last_x = last_x;
    x = in_edx(frame.first_x);
    y = in_ebx(frame.first_y);
    end = in_esi(frame.last_x);
    world_inputs(x, y, end);
}

#pragma aux right_side_in_ebp parm [eax] value [ebp];
unsigned long right_side_in_ebp(unsigned long right_side)
{
    return right_side;
}

#pragma aux rebase_first_wall_point parm [eax] [edx] [ebx] [esi];
void rebase_first_wall_point(unsigned long side, unsigned long first_x,
                             unsigned long first_y, unsigned long last_y)
{
    volatile WallWindingFrame frame;
    unsigned long y, camera;
    frame_address(&frame);
    frame.last_y = last_y;
    frame.right_side = side;
    camera = in_eax(view_x);
    y = in_edi(frame.last_y);
    /* Placement omits the private copy of last Y from EDI to ESI. */
    first_x = in_edx(first_x + camera);
    camera = in_eax(view_y);
    frame.first_x = first_x;
    first_y = in_ebx(first_y + camera);
    position_inputs(first_y, y);
}

#pragma aux clear_wall_swap_byte parm [edx] value [edx];
unsigned long clear_wall_swap_byte(unsigned long value)
{
    RegisterWord result;
    result.raw = value;
    result.bytes[1] = 0;
    return result.raw;
}

#pragma aux rebase_last_wall_point parm [ebx] [esi] [edi] [edx];
void rebase_last_wall_point(unsigned long first_y, unsigned long last_x,
                            unsigned long last_y, unsigned long right_depth)
{
    volatile WallWindingFrame frame;
    unsigned long camera, depth, right_side, left_side;
    frame_address(&frame);
    frame.right_depth = right_depth;
    camera = in_eax(view_x);
    frame.first_y = first_y;
    depth = in_ebx(frame.right_depth);
    last_x = in_esi(last_x + camera);
    camera = in_eax(view_y);
    frame.last_x = last_x;
    last_y = in_edi(last_y + camera);
    right_side = in_esi(side_in_ebp());
    frame.last_y = last_y;
    facing_inputs(depth, right_side, last_y);
}

#pragma aux wall_cross_inputs parm [eax] [esi];
void wall_cross_inputs(unsigned long depth, unsigned long right_side)
{
    volatile WallWindingFrame frame;
    unsigned long left_depth, left_side;
    frame_address(&frame);
    frame.left_depth = depth;
    right_side = in_esi(0UL - right_side);
    left_side = in_eax(side_in_ecx());
    left_depth = in_edi(frame.left_depth);
    frame.swapped = swapped_in_dh();
    facing_inputs(left_side, right_side, left_depth);
}

#pragma aux wall_winding_gate parm [edx] value [eax];
int wall_winding_gate(long high)
{
    return high < 0;
}

#pragma aux wall_one_sided parm [eax] value [eax];
int wall_one_sided(unsigned long flags)
{
    volatile WallWindingFrame frame;
    frame_address(&frame);
    frame.flags = flags;
    return (*(volatile unsigned char *)&frame.flags & 64U) != 0;
}

#pragma aux swap_wall_endpoints parm [edi] [eax] [edx];
void swap_wall_endpoints(unsigned long left_depth, unsigned long right_depth,
                         unsigned long last_x)
{
    volatile WallWindingFrame frame;
    unsigned long scratch, x, y;
    unsigned char swapped;
    swap_frame_address(&frame);
    frame.right_depth = right_depth;
    frame.last_x = last_x;
    right_depth = in_eax(frame.right_depth);
    frame.temporary = left_depth;
    frame.left_depth = right_depth;
    x = in_eax(frame.first_x);
    frame.temporary = x;
    x = in_eax(frame.last_x);
    swapped = in_bh(1);
    frame.first_x = x;
    scratch = in_eax(frame.temporary);
    frame.left_side = side_in_ebp();
    frame.last_x = scratch;
    y = in_eax(frame.first_y);
    frame.right_side = side_in_ecx();
    frame.temporary = y;
    y = in_eax(frame.last_y);
    frame.right_depth = left_depth;
    frame.first_y = y;
    scratch = in_eax(frame.temporary);
    frame.swapped = swapped;
    frame.last_y = scratch;
}
