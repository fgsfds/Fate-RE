/* Reject disjoint or hidden wall-sprite occluders and stage their geometry.
 * The build places selected instruction ranges into the shared drawsprite frame.
 * Register-only Watcom declarations specify the live values at those boundaries.
 */
typedef struct {
    unsigned char before_wall[0x24];
    unsigned long wall_y2, wall_x2, wall_y1, wall_x1, near_side;
    unsigned long record;
    unsigned char before_bounds[4];
    long clip_last, clip_first;
    unsigned char before_sprite_endpoints[8];
    unsigned long last_y, last_x, first_y, first_x;
} WallOcclusionFrame;

extern const volatile long left_screen, right_screen, left_clip_depth, right_clip_depth;
extern const volatile long occlusion_order[], occlusion_first[], occlusion_last[];
extern const volatile long depth_at_first[], depth_at_last[];
extern const volatile short occluding_wall[];
extern const volatile long wall_x[], wall_y[];
extern const volatile short wall_point2[];
extern void frame_address(volatile WallOcclusionFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];
extern void frame_address_ebx(volatile WallOcclusionFrame *);
#pragma aux frame_address_ebx = "" parm [ebx] modify exact [];
extern void frame_address_ecx(volatile WallOcclusionFrame *);
#pragma aux frame_address_ecx = "" parm [ecx] modify exact [];
extern void frame_address_esi(volatile WallOcclusionFrame *);
#pragma aux frame_address_esi = "" parm [esi] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long in_esi(unsigned long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned long in_edi(unsigned long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long in_ebp_read(void);
#pragma aux in_ebp_read = "" value [ebp] modify exact [];

#define ARRAY_AT(type, name, byte_offset) (*(const volatile type *)((const volatile unsigned char *)name + (byte_offset)))

#pragma aux wall_occluder_right_overlap parm [ecx] value [eax];
int wall_occluder_right_overlap(long order)
{
    volatile WallOcclusionFrame frame;
    unsigned long record;
    long right;
    frame_address(&frame);
    record = in_eax(occlusion_order[order]);
    frame.record = record;
    record = in_eax(record << 2);
    right = in_ebx(right_screen);
    return right >= ARRAY_AT(long, occlusion_first, record);
}

#pragma aux wall_occluder_left_overlap parm [eax] value [eax];
int wall_occluder_left_overlap(unsigned long record)
{
    long left = in_ecx(left_screen);
    return left <= ARRAY_AT(long, occlusion_last, record);
}

#pragma aux wall_occluder_depth_min parm [eax] value [eax];
long wall_occluder_depth_min(unsigned long record)
{
    volatile WallOcclusionFrame frame;
    long right, minimum;
    frame_address(&frame);
    frame.clip_first = in_edx(ARRAY_AT(long, occlusion_first, record));
    right = in_edx(ARRAY_AT(long, occlusion_last, record));
    minimum = in_esi(ARRAY_AT(long, depth_at_first, record));
    frame.clip_last = right;
    right = in_edx(ARRAY_AT(long, depth_at_last, record));
    if (right < minimum)
        return right;
    return minimum;
}

extern void far_depth_inputs(long, long);
#pragma aux far_depth_inputs = "" parm [edx] [edi] modify exact [];
extern void near_depth_inputs(long, long);
#pragma aux near_depth_inputs = "" parm [edx] [ebx] modify exact [];

void load_far_depths(void)
{
    long left = in_edx(left_clip_depth);
    long right = in_edi(right_clip_depth);
    far_depth_inputs(left, right);
}

void load_near_depths(void)
{
    long left = in_edx(left_clip_depth);
    long right = in_ebx(right_clip_depth);
    near_depth_inputs(left, right);
}

#pragma aux choose_far_depth parm [edx] [edi] value [edx];
long choose_far_depth(long left, long right)
{
    if (left <= right)
        left = right;
    return left;
}

#pragma aux choose_near_depth parm [edx] [ebx] value [edx];
long choose_near_depth(long left, long right)
{
    if (left >= right)
        left = right;
    return left;
}

#pragma aux compare_occlusion_depth parm [edx] [eax] value [eax];
int compare_occlusion_depth(long sprite_depth, long wall_depth)
{
    return sprite_depth > wall_depth;
}

#pragma aux wall_occluder_max_first parm [eax] value [edx];
long wall_occluder_max_first(unsigned long record)
{
    volatile WallOcclusionFrame frame;
    frame_address(&frame);
    frame.record = record;
    record = in_eax(frame.record);
    record = in_eax(record << 2);
    return ARRAY_AT(long, depth_at_last, record);
}

#pragma aux wall_occluder_max_second parm [eax] value [ebp];
long wall_occluder_max_second(unsigned long record)
{
    return ARRAY_AT(long, depth_at_first, record);
}

#pragma aux wall_maximum_is_last parm [edx] value [eax];
int wall_maximum_is_last(long last)
{
    return last > (long)in_ebp_read();
}

#pragma aux last_depth_in_eax parm [edx] value [eax];
long last_depth_in_eax(long last)
{
    return last;
}

#pragma aux first_depth_in_eax value [eax];
long first_depth_in_eax(void)
{
    return in_ebp_read();
}

#pragma aux wall_occluder_depth_sentinel value [ebp];
long wall_occluder_depth_sentinel(void)
{
    return (-2147483647L - 1);
}

#pragma aux wall_vertex_first parm [eax] value [eax];
unsigned long wall_vertex_first(unsigned long record)
{
    volatile WallOcclusionFrame frame;
    frame_address(&frame);
    frame.record = record;
    record = in_eax(frame.record);
    return (unsigned long)occluding_wall[record] << 5;
}

#pragma aux wall_vertex_second parm [eax] value [ebp];
long wall_vertex_second(unsigned long offset)
{
    return ARRAY_AT(short, wall_point2, offset);
}

#pragma aux wall_vertex_second_offset value [ebp];
unsigned long wall_vertex_second_offset(void)
{
    return in_ebp_read() << 5;
}

#pragma aux read_wall_x parm [eax] value [edx];
long read_wall_x(unsigned long offset)
{
    return ARRAY_AT(long, wall_x, offset);
}

#pragma aux read_wall_y parm [eax] value [edx];
long read_wall_y(unsigned long offset)
{
    return ARRAY_AT(long, wall_y, offset);
}

#pragma aux stage_wall_first_x parm [edx];
void stage_wall_first_x(unsigned long point)
{
    volatile WallOcclusionFrame frame;
    frame_address(&frame);
    frame.wall_x1 = point;
}

#pragma aux stage_wall_first_y parm [edx];
void stage_wall_first_y(unsigned long point)
{
    volatile WallOcclusionFrame frame;
    frame_address(&frame);
    frame.wall_y1 = point;
}

#pragma aux stage_wall_second_x parm [eax];
void stage_wall_second_x(unsigned long sprite_y)
{
    volatile WallOcclusionFrame frame;
    unsigned long point;
    frame_address_ecx(&frame);
    frame.first_y = sprite_y;
    point = in_edx(ARRAY_AT(long, wall_x, in_ebp_read()));
    in_ebx(frame.first_y);
    frame.wall_x2 = point;
}

#pragma aux stage_wall_second_y parm [eax];
void stage_wall_second_y(unsigned long first_x)
{
    volatile WallOcclusionFrame frame;
    unsigned long point;
    frame_address_esi(&frame);
    frame.wall_x1 = first_x;
    point = in_edx(ARRAY_AT(long, wall_y, in_ebp_read()));
    in_ecx(frame.wall_x1);
    frame.wall_y2 = point;
}

extern void product_registers(unsigned long, unsigned long, unsigned long);
#pragma aux product_registers = "" parm [ecx] [edx] [ebx] modify exact [];

#pragma aux wall_cross_term_left parm [eax] [ecx] [ebx] [edx];
void wall_cross_term_left(unsigned long wall_x2, unsigned long wall_x1,
                          unsigned long sprite_y1, unsigned long wall_y1)
{
    volatile WallOcclusionFrame frame;
    unsigned long y;
    frame_address(&frame);
    frame.wall_x2 = wall_x2;
    frame.wall_y1 = wall_y1;
    wall_x2 = in_edx(frame.wall_x2);
    y = in_esi(frame.wall_y1);
    wall_x2 = in_edx(wall_x2 - wall_x1);
    sprite_y1 = in_ebx(sprite_y1 - y);
    product_registers(wall_x2 * sprite_y1, wall_x2, sprite_y1);
}


#pragma aux wall_first_vertex_x_in_ebp parm [eax] value [ebp];
unsigned long wall_first_vertex_x_in_ebp(unsigned long first_x)
{
    volatile WallOcclusionFrame frame;
    frame_address(&frame);
    frame.wall_x1 = first_x;
    return frame.wall_x1;
}

#pragma aux wall_cross_first_endpoint parm [ecx] [eax] [ebx] [edx] value [ecx];
unsigned long wall_cross_first_endpoint(unsigned long first_term, unsigned long first_y,
                                        unsigned long sprite_x, unsigned long second_y)
{
    volatile WallOcclusionFrame frame;
    unsigned long y;
    frame_address(&frame);
    frame.wall_y1 = first_y;
    frame.wall_y2 = second_y;
    frame.first_x = sprite_x;
    y = in_edi(frame.wall_y1);
    second_y = in_esi(frame.wall_y2);
    sprite_x = in_ebx(frame.first_x);
    second_y = in_esi(second_y - y);
    sprite_x = in_ebx(sprite_x - in_ebp_read());
    sprite_x = in_ebx(sprite_x * second_y);
    return first_term - sprite_x;
}

extern unsigned long wall_dy_in_esi(void);
#pragma aux wall_dy_in_esi = "" value [esi] modify exact [];
extern unsigned long wall_dx_in_edx(void);
#pragma aux wall_dx_in_edx = "" value [edx] modify exact [];

#pragma aux wall_cross_second_x parm [ebx] [edi] value [ebx];
unsigned long wall_cross_second_x(unsigned long sprite_y, unsigned long wall_y)
{
    volatile WallOcclusionFrame frame;
    frame_address_ecx(&frame);
    frame.last_y = sprite_y;
    sprite_y = in_ebx(frame.last_y);
    sprite_y = in_ebx(sprite_y - wall_y);
    return sprite_y * wall_dx_in_edx();
}

#pragma aux wall_last_sprite_x_in_ebp parm [eax] value [ebp];
unsigned long wall_last_sprite_x_in_ebp(unsigned long last_x)
{
    volatile WallOcclusionFrame frame;
    frame_address(&frame);
    frame.last_x = last_x;
    return frame.last_x;
}

#pragma aux wall_cross_second_y parm [eax] [edx] value [ebp];
unsigned long wall_cross_second_y(unsigned long sprite_x, unsigned long wall_x_value)
{
    volatile WallOcclusionFrame frame;
    frame_address(&frame);
    frame.last_x = sprite_x;
    frame.wall_x1 = wall_x_value;
    return (in_ebp_read() - frame.wall_x1) * wall_dy_in_esi();
}

#pragma aux merge_wall_cross parm [ebx] value [ebp];
unsigned long merge_wall_cross(unsigned long x)
{
    return x - in_ebp_read();
}

#pragma aux compare_wall_cross_sign parm [ecx] value [eax];
int compare_wall_cross_sign(unsigned long left)
{
    volatile WallOcclusionFrame frame;
    unsigned long pair;
    frame_address(&frame);
    pair = in_ebx(left);
    pair = in_ebx(pair ^ in_ebp_read());
    frame.near_side = left;
    return (long)pair >= 0;
}

#pragma aux sum_wall_cross parm [ecx] value [ebp];
unsigned long sum_wall_cross(unsigned long left)
{
    return in_ebp_read() + left;
}
