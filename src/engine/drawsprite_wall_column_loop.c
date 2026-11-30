/* Emit and clamp the wall-sprite texture columns from the reciprocal samples. */
typedef struct {
    unsigned long previous_sample;
    unsigned char before_numerator[0x1c];
    unsigned long numerator;
    unsigned char before_loop_limit[0x14];
    unsigned long loop_limit, midpoint;
    unsigned char before_width[0x20];
    long tile_width;
    unsigned long flags;
    unsigned char before_increments[0x4c];
    unsigned long width_step, depth_step;
    unsigned char before_swap[8];
    unsigned char swapped;
} WallColumnFrame;

typedef union {
    unsigned long raw;
    unsigned char bytes[4];
} RegisterWord;

extern volatile long left_screen, right_screen;
extern volatile long texture_columns[], texture_previous[], texture_two_back[], texture_three_back[], texture_five_back[];
extern void frame_address(volatile WallColumnFrame *);
#pragma aux frame_address = "" parm [edx] modify exact [];
extern void frame_address_ecx(volatile WallColumnFrame *);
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
extern unsigned long column_in_ebp(void);
#pragma aux column_in_ebp = "" value [ebp] modify exact [];
extern unsigned long sample_in_esi(void);
#pragma aux sample_in_esi = "" value [esi] modify exact [];
extern unsigned long denominator_in_edi(void);
#pragma aux denominator_in_edi = "" value [edi] modify exact [];
extern void sample_ready(unsigned long, unsigned long, unsigned long);
#pragma aux sample_ready = "" parm [eax] [edx] [esi] modify exact [];
extern void next_column_ready(unsigned long, unsigned long);
#pragma aux next_column_ready = "" parm [eax] [edx] modify exact [];

#pragma aux first_texture_sample parm [eax];
void first_texture_sample(unsigned long value)
{
    unsigned long column, raster;
    value = in_esi(value);
    raster = in_edx(value);
    column = in_eax(left_screen);
    raster = in_edx((long)raster >> 8);
    texture_columns[column] = raster;
    sample_ready(column, raster, value);
}

#pragma aux first_four_column_end parm [eax] value [ebp];
unsigned long first_four_column_end(unsigned long column)
{
    return column + 4UL;
}

extern void step_ready(unsigned long, unsigned long);
#pragma aux step_ready = "" parm [edi] [edx] modify exact [];

#pragma aux step_wall_reciprocal parm [eax] [edx] [ecx];
void step_wall_reciprocal(unsigned long width_step, unsigned long depth_step, unsigned long numerator)
{
    volatile WallColumnFrame frame;
    unsigned long denominator;
    frame_address_ecx(&frame);
    frame.width_step = width_step;
    frame.depth_step = depth_step;
    frame.numerator = numerator;
    width_step = in_eax(frame.width_step);
    depth_step = in_ebx(frame.depth_step);
    numerator = in_edx(frame.numerator);
    denominator = in_edi(denominator_in_edi() + depth_step);
    numerator = in_edx(numerator + width_step);
    step_ready(denominator, numerator);
}

#pragma aux store_wall_numerator parm [edx];
void store_wall_numerator(unsigned long numerator)
{
    volatile WallColumnFrame frame;
    frame_address_ecx(&frame);
    in_eax(numerator);
    frame.numerator = numerator;
}

#pragma aux store_fourth_column parm [eax];
void store_fourth_column(unsigned long sample)
{
    volatile WallColumnFrame frame;
    unsigned long raster;
    frame_address(&frame);
    raster = in_ebx(sample);
    raster = in_ebx((long)raster >> 8);
    frame.previous_sample = sample_in_esi();
    texture_columns[column_in_ebp()] = raster;
}

#pragma aux store_second_interpolated_column parm [eax] [edx];
void store_second_interpolated_column(unsigned long sample, unsigned long previous)
{
    volatile WallColumnFrame frame;
    unsigned long sum, mid;
    frame_address_ecx(&frame);
    frame.previous_sample = previous;
    sum = in_ebx(frame.previous_sample);
    sum = in_ebx(sum + sample);
    mid = in_ecx(sum);
    mid = in_ecx((long)mid >> 1);
    sum = in_ebx((long)sum >> 9);
    frame.midpoint = mid;
    texture_two_back[column_in_ebp()] = sum;
}

extern void frame_address_edi(volatile WallColumnFrame *);
#pragma aux frame_address_edi = "" parm [edi] modify exact [];

#pragma aux store_first_interpolated_column parm [ebx] [edx];
void store_first_interpolated_column(unsigned long midpoint, unsigned long previous)
{
    volatile WallColumnFrame frame;
    unsigned long sum;
    frame_address_edi(&frame);
    frame.previous_sample = previous;
    sum = midpoint;
    sum = in_ebx(sum + frame.previous_sample);
    texture_three_back[column_in_ebp()] = (long)sum >> 9;
}

#pragma aux prepare_third_interpolated_column parm [eax] [edx];
void prepare_third_interpolated_column(unsigned long sample, unsigned long midpoint)
{
    volatile WallColumnFrame frame;
    frame_address_ecx(&frame);
    frame.midpoint = midpoint;
    midpoint = in_ebx(frame.midpoint);
    sample = in_esi(sample);
    next_column_ready(sample, in_edx(sample + midpoint));
}

#pragma aux advance_four_columns value [ebp];
unsigned long advance_four_columns(void)
{
    return column_in_ebp() + 4UL;
}

#pragma aux store_third_interpolated_column parm [edx];
void store_third_interpolated_column(unsigned long sum)
{
    sum = in_edx((long)sum >> 9);
    texture_five_back[column_in_ebp()] = sum;
}

#pragma aux more_wall_columns parm [eax] value [eax];
int more_wall_columns(long limit)
{
    volatile WallColumnFrame frame;
    frame_address(&frame);
    frame.loop_limit = limit;
    return (long)column_in_ebp() <= (long)frame.loop_limit;
}

int first_column_in_range(void)
{
    unsigned long offset = in_eax(left_screen);
    offset = in_eax(offset * 4UL);
    return *(volatile long *)((volatile unsigned char *)texture_columns + offset) >= 0;
}

#pragma aux clamp_first_wall_column parm [eax];
void clamp_first_wall_column(unsigned long offset)
{
    *(volatile long *)((volatile unsigned char *)texture_columns + offset) = in_ebx(0);
}

#pragma aux last_column_in_range parm [eax] value [eax];
int last_column_in_range(long width)
{
    volatile WallColumnFrame frame;
    unsigned long offset;
    frame_address_ecx(&frame);
    frame.tile_width = width;
    offset = in_edx(right_screen);
    offset = in_edx(offset * 4UL);
    width = in_ecx(frame.tile_width);
    return width > *(volatile long *)((volatile unsigned char *)texture_columns + offset);
}

#pragma aux clamp_last_wall_column parm [ecx] [edx];
void clamp_last_wall_column(unsigned long width, unsigned long offset)
{
    *(volatile long *)((volatile unsigned char *)texture_columns + offset) = in_eax(width - 1UL);
}


#pragma aux wall_x_flip_bit parm [eax] value [eax];
int wall_x_flip_bit(unsigned long flags)
{
    volatile WallColumnFrame frame;
    frame_address(&frame);
    frame.flags = flags;
    flags = in_eax(frame.flags & 4UL);
    return (long)flags > 0;
}

#pragma aux wall_columns_mirrored parm [eax] [edx] value [eax];
int wall_columns_mirrored(unsigned long flip, unsigned long swapped)
{
    volatile WallColumnFrame frame;
    RegisterWord winding;
    frame_address_edi(&frame);
    frame.swapped = swapped;
    flip = in_edx(flip);
    winding.raw = in_eax(0);
    flip = in_edx(flip & 255UL);
    winding.bytes[0] = frame.swapped;
    return (long)in_eax(winding.raw ^ flip) > 0;
}

#pragma aux wall_mirror_first_column value [ebp];
long wall_mirror_first_column(void)
{
    return left_screen;
}

#pragma aux wall_mirror_limit parm [eax];
void wall_mirror_limit(unsigned long width)
{
    volatile WallColumnFrame frame;
    frame_address_edi(&frame);
    frame.tile_width = width;
    width = in_eax(frame.tile_width);
    width = in_eax(width - 1UL);
    in_ecx(right_screen);
    frame.loop_limit = width;
}

#pragma aux reverse_wall_column parm [eax];
void reverse_wall_column(unsigned long edge)
{
    volatile WallColumnFrame frame;
    unsigned long sample, current;
    frame_address_ecx(&frame);
    frame.loop_limit = edge;
    edge = in_edx(frame.loop_limit);
    current = column_in_ebp();
    sample = in_esi(texture_columns[current]);
    texture_previous[current + 1] = edge - sample;
}

#pragma aux finish_wall_mirror parm [ecx] value [eax];
int finish_wall_mirror(long right)
{
    return (long)column_in_ebp() <= right;
}

#pragma aux restore_reciprocal_argument parm [edi] value [eax];
unsigned long restore_reciprocal_argument(unsigned long denominator)
{
    return denominator;
}

#pragma aux wall_next_column value [ebp];
unsigned long wall_next_column(void)
{
    return column_in_ebp() + 1UL;
}

#pragma aux store_reversed_wall_column parm [edx];
void store_reversed_wall_column(unsigned long column)
{
    texture_previous[column_in_ebp()] = column;
}

#pragma aux load_midpoint_in_ebx parm [ecx] value [ebx];
unsigned long load_midpoint_in_ebx(unsigned long midpoint)
{
    return midpoint;
}
