/* Select the floor-sprite mapping corner and stage its projected axis. */
typedef unsigned long Word;

typedef struct {
    unsigned char pad0[0x1c];
    Word depth_delta;
    unsigned char pad1[0x14];
    Word second_corner;
    unsigned char pad2[4];
    Word corner_swap;
    unsigned char before_flags[0x24];
    Word flags;
    unsigned char pad3[0x44];
    Word corner_index;
} FloorAxisFrame;

extern volatile Word floor_eye_height[], floor_side[], floor_depth[];
extern volatile Word mapped_floor_side, mapped_floor_depth, mapped_floor_height;
extern const volatile Word globalposz, floor_z_scale;
extern void use_frame(volatile FloorAxisFrame *);
#pragma aux use_frame = "" parm [edi] modify exact [];
extern Word in_eax(Word), in_ebx(Word), in_ecx(Word), in_edx(Word), in_esi(Word), in_edi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern void height_ratio_inputs(Word, Word, Word);
#pragma aux height_ratio_inputs = "" parm [eax] [ebx] [ecx] modify exact [];

#pragma aux floor_height_ratio_inputs parm [eax] [edi];
void floor_height_ratio_inputs(const volatile Word *position, Word previous)
{
    volatile FloorAxisFrame frame;
    Word z, center, scale;
    use_frame(&frame);
    center = in_ecx(globalposz);
    z = in_eax(position[2]);
    scale = in_ebx(floor_z_scale);
    z = in_eax(z - center);
    in_ecx(81920UL);
    frame.depth_delta = previous;
    height_ratio_inputs(z, scale, 81920UL);
}

#pragma aux floor_height_visible parm [eax];
int floor_height_visible(Word height)
{
    floor_eye_height[0] = height;
    return height != 0;
}

extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = "" parm [dl] value [dl] modify exact [];
#pragma aux load_floor_mapping_flags parm [eax] value [dl];
unsigned char load_floor_mapping_flags(Word flags)
{
    volatile FloorAxisFrame frame;
    use_frame(&frame);
    frame.flags = flags;
    return in_dl(*(const volatile unsigned char *)&frame.flags);
}

extern unsigned char from_dl(void);
#pragma aux from_dl = "" value [dl] modify exact [];

#pragma aux publish_floor_height parm [eax] value [ecx];
int publish_floor_height(Word height)
{
    floor_eye_height[1] = height;
    floor_eye_height[2] = height;
    floor_eye_height[3] = height;
    return (from_dl() & 4) != 0;
}

#define AT(table, offset) (*(volatile Word *)((volatile unsigned char *)(table) + (offset)))

#pragma aux publish_floor_mapping_base parm [esi];
void publish_floor_mapping_base(Word corner)
{
    corner = in_esi(corner * 4UL);
    mapped_floor_side = in_eax(AT(floor_side, corner)) << 12;
    mapped_floor_depth = in_eax(AT(floor_depth, corner)) << 12;
    mapped_floor_height = in_eax(AT(floor_eye_height, corner)) << 12;
}


extern Word from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern void frame_ecx(volatile FloorAxisFrame *);
#pragma aux frame_ecx = "" parm [ecx] modify exact [];

#pragma aux save_height_delta parm [edi];
void save_height_delta(Word coordinate)
{
    volatile FloorAxisFrame frame;
    frame_ecx(&frame);
    frame.depth_delta = coordinate;
}

#pragma aux normal_second_corner value [ebp];
Word normal_second_corner(void)
{
    return 1;
}

#pragma aux record_normal_second_corner value [ebp];
Word record_normal_second_corner(void)
{
    volatile FloorAxisFrame frame;
    use_frame(&frame);
    in_esi(0);
    frame.second_corner = from_ebp();
    return 3;
}

extern void frame_edx(volatile FloorAxisFrame *);
#pragma aux frame_edx = "" parm [edx] modify exact [];

#pragma aux record_flipped_second_corner value [ebp];
Word record_flipped_second_corner(void)
{
    volatile FloorAxisFrame frame;
    Word other;
    frame_edx(&frame);
    in_esi(1);
    other = in_edi(0);
    frame.second_corner = other;
    return 2;
}

extern void mapping_registers(Word, Word, Word, Word, Word);
#pragma aux mapping_registers = "" parm [eax] [ebx] [edi] [esi] [ecx] modify exact [];

#pragma aux floor_axis_deltas parm [eax] [esi];
void floor_axis_deltas(Word other, Word base)
{
    volatile FloorAxisFrame frame;
    Word near_depth, far_depth, near_side, far_side;
    use_frame(&frame);
    frame.second_corner = other;
    other = in_eax(frame.second_corner);
    frame.corner_index = base;
    near_depth = in_ecx(AT(floor_depth, base));
    far_depth = in_edx(floor_depth[other]);
    near_side = in_esi(AT(floor_side, base));
    far_depth = in_edx(far_depth - near_depth);
    far_side = in_ecx(floor_side[other]);
    in_ebx(far_depth);
    far_side = in_ecx(far_side - near_side);
    mapping_registers(far_depth, far_depth, far_side, far_side, far_side);
    frame.depth_delta = far_depth;
}

#pragma aux get_other_floor_depth parm [eax] value [edx];
Word get_other_floor_depth(Word corner)
{
    return floor_depth[corner];
}

#pragma aux get_other_floor_side parm [eax] value [ecx];
Word get_other_floor_side(Word corner)
{
    return floor_side[corner];
}

extern Word axis_length_in_esi(void);
#pragma aux axis_length_in_esi = "" value [esi] modify exact [];
extern unsigned long end_corner_in_ebp(void);
#pragma aux end_corner_in_ebp = "" value [ebp] modify exact [];

#pragma aux floor_axis_non_degenerate parm [eax];
int floor_axis_non_degenerate(Word component)
{
    if ((long)component < 0)
        component = 0UL - component;
    return ((long)component >> 13) < (long)axis_length_in_esi();
}

#pragma aux save_floor_length parm [eax] value [esi];
Word save_floor_length(Word length_squared)
{
    return length_squared;
}

#pragma aux get_axis_numerator parm [eax] value [eax];
Word get_axis_numerator(Word axis)
{
    volatile FloorAxisFrame frame;
    use_frame(&frame);
    frame.depth_delta = axis;
    return frame.depth_delta;
}

#pragma aux stage_axis_denominator value [ebx];
Word stage_axis_denominator(void)
{
    return axis_length_in_esi();
}

extern void hold_scaled_numerator(Word, Word);
#pragma aux hold_scaled_numerator = "" parm [eax] [edx] modify exact [];

#pragma aux stage_axis_numerator parm [eax];
void stage_axis_numerator(Word axis)
{
    Word high = in_edx((long)axis >> 14);
    Word low = in_eax(axis << 18);
    hold_scaled_numerator(low, high);
}

#pragma aux transfer_axis_side parm [ecx] value [eax];
Word transfer_axis_side(Word side)
{
    return side;
}

extern volatile Word floor_map_column_x, floor_map_column_y, floor_map_row_x, floor_map_row_y;

#pragma aux set_floor_map_column_x parm [eax];
void set_floor_map_column_x(Word axis)
{
    floor_map_column_x = axis;
}

#pragma aux set_floor_map_column_y parm [eax];
void set_floor_map_column_y(Word axis)
{
    floor_map_column_y = axis;
}

#pragma aux set_floor_map_row_x parm [eax];
void set_floor_map_row_x(Word axis)
{
    floor_map_row_x = axis;
}

#pragma aux set_floor_map_row_y parm [eax];
void set_floor_map_row_y(Word axis)
{
    floor_map_row_y = axis;
}

#pragma aux load_axis_corner_slot parm [eax] value [edx];
Word load_axis_corner_slot(Word slot)
{
    volatile FloorAxisFrame frame;
    use_frame(&frame);
    frame.corner_index = slot;
    return frame.corner_index;
}

#pragma aux get_row_end_side value [ecx];
Word get_row_end_side(void)
{
    return floor_side[end_corner_in_ebp()];
}

#pragma aux get_row_end_depth value [eax];
Word get_row_end_depth(void)
{
    return floor_depth[end_corner_in_ebp()];
}

#pragma aux get_row_start_depth parm [edx] value [edi];
Word get_row_start_depth(Word slot)
{
    return AT(floor_depth, slot);
}

#pragma aux get_row_start_side parm [edx] value [ebp];
Word get_row_start_side(Word slot)
{
    return AT(floor_side, slot);
}

#pragma aux stage_row_axis parm [eax] [ecx] [edi];
void stage_row_axis(Word depth, Word side, Word base_depth)
{
    volatile FloorAxisFrame frame;
    frame_edx(&frame);
    depth = in_eax(depth - base_depth);
    side = in_ecx(side - from_ebp());
    in_ebx(depth);
    in_edi(side);
    in_esi(side);
    frame.depth_delta = depth;
}

int floor_back_face(void)
{
    return (long)floor_eye_height[0] < 0;
}

#pragma aux reverse_floor_corners parm [eax];
void reverse_floor_corners(Word saved)
{
    volatile FloorAxisFrame frame;
    use_frame(&frame);
    frame.corner_swap = saved;
    frame.corner_swap = in_eax(floor_side[1]);
    floor_side[1] = in_eax(floor_side[3]);
    floor_side[3] = in_eax(frame.corner_swap);
    frame.corner_swap = in_eax(floor_depth[1]);
    floor_depth[1] = in_eax(floor_depth[3]);
    floor_depth[3] = in_eax(frame.corner_swap);
}
