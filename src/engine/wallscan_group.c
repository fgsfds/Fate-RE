/* Store per-lane clip and texture state for opaque four-column spans.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    long top[4], bottom[4];
    long first, distance, last;
    unsigned char before_palette[4];
    long common_bottom;
    unsigned char before_step[0x10];
    long step;
    Dword destination;
    unsigned char before_column[4];
    long column;
    unsigned char before_hidden[4];
    unsigned char hidden, before_lane[0xb];
    unsigned char saved_registers_and_return[0x10];
    const volatile long *depth;
} OpaqueWallFrame;

extern const volatile long globalhoriz;
extern volatile Dword raster_group_texture_offsets[], raster_group_increments[], raster_group_positions[];
extern const unsigned char *volatile raster_palette, *volatile group_palette_1;

extern Dword eax(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword rax(void), rbx(void), rcx(void), rdx(void), rsi(void), rdi(void), rbp(void);
#pragma aux rax = "" value [eax] modify exact [];
#pragma aux rbx = "" value [ebx] modify exact [];
#pragma aux rcx = "" value [ecx] modify exact [];
#pragma aux rdx = "" value [edx] modify exact [];
#pragma aux rsi = "" value [esi] modify exact [];
#pragma aux rdi = "" value [edi] modify exact [];
#pragma aux rbp = "" value [ebp] modify exact [];
extern unsigned char in_al(unsigned char), in_dl(unsigned char);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux in_dl = "" parm [dl] value [dl] modify exact [];
extern void group_frame(volatile OpaqueWallFrame *);
#pragma aux group_frame = "" parm [edx] modify exact [];

void save_opaque_group_top(void)
{
    volatile OpaqueWallFrame frame;
    group_frame(&frame);
    frame.top[rbx()] = (long)rbp();
}

#pragma aux inclusive_opaque_group_bottom value [ebp];
Dword inclusive_opaque_group_bottom(void)
{
    return rbp() - 1;
}

int save_opaque_group_bottom(void)
{
    volatile OpaqueWallFrame frame;
    long top;
    Dword lane;
    group_frame(&frame);
    lane = rbx();
    top = edx(frame.top[lane]);
    frame.bottom[lane] = (long)rbp();
    return (long)rbp() >= top;
}

#pragma aux opaque_group_wall_column value [ebp];
Dword opaque_group_wall_column(void)
{
    return rdi();
}

void record_opaque_group_texture(void)
{
    raster_group_texture_offsets[rbx()] = rbp();
}

void record_opaque_group_step(void)
{
    ecx(globalhoriz);
    raster_group_increments[rbx()] = rbp();
}

#pragma aux opaque_group_top_relative value [ebp];
Dword opaque_group_top_relative(void)
{
    volatile OpaqueWallFrame frame;
    group_frame(&frame);
    return (Dword)frame.top[rbx()] - rcx();
}

#pragma aux opaque_group_project_top value [ebp];
Dword opaque_group_project_top(void)
{
    Dword step = esi(raster_group_increments[rbx()]);
    return (rbp() + 1) * step;
}

void save_opaque_group_position(void)
{
    raster_group_positions[rbx()] = rbp();
}

#pragma aux opaque_group_next_lane value [ebx];
Dword opaque_group_next_lane(void)
{
    return rbx() - 1;
}

#pragma aux opaque_group_previous_column value [edi];
Dword opaque_group_previous_column(void)
{
    return rdi() - rcx();
}

int opaque_all_group_lanes_clipped(void)
{
    volatile OpaqueWallFrame frame;
    group_frame(&frame);
    in_al(frame.hidden);
    return rax() == 15;
}

void find_opaque_first_group_depth(void)
{
    volatile OpaqueWallFrame frame;
    Dword depth, x;
    group_frame(&frame);
    depth = edx((Dword)frame.depth);
    x = eax(rax() << 2);
    eax(x + depth);
}

void read_opaque_group_distance(void)
{
    volatile OpaqueWallFrame frame;
    group_frame(&frame);
    esi(frame.distance);
}

void save_opaque_group_left_palette(void)
{
    raster_palette = (const unsigned char *)rdx();
}

#define OPAQUE_LANE_BIT(name, bit) \
Dword name(void) \
{ \
    volatile OpaqueWallFrame frame; \
    unsigned char hidden; \
    group_frame(&frame); \
    hidden = in_al(frame.hidden); \
    in_al(hidden & bit); \
    return rax() & 255; \
}

OPAQUE_LANE_BIT(opaque_group_outer_lanes_clipped, 9)
OPAQUE_LANE_BIT(opaque_lane_zero_clipped, 1)
OPAQUE_LANE_BIT(opaque_lane_one_clipped, 2)
OPAQUE_LANE_BIT(opaque_lane_two_clipped, 4)
OPAQUE_LANE_BIT(opaque_lane_three_clipped, 8)

void find_opaque_first_inner_depth(void)
{
    volatile OpaqueWallFrame frame;
    group_frame(&frame);
    eax(rax() + frame.step);
}

void scale_opaque_inner_depth_offset(void)
{
    Dword x = eax(rax() << 2);
    eax(x + rsi());
}

void read_opaque_group_second_inner_column(void)
{
    volatile OpaqueWallFrame frame;
    group_frame(&frame);
    eax(frame.step);
    edi(frame.column);
}

void save_opaque_group_first_inner_palette(void)
{
    group_palette_1 = (const unsigned char *)rdx();
}

#pragma aux publish_opaque_group_bottom parm [eax];
int publish_opaque_group_bottom(long bottom)
{
    volatile OpaqueWallFrame frame;
    unsigned char hidden;
    group_frame(&frame);
    hidden = in_dl(frame.hidden);
    frame.common_bottom = bottom;
    return hidden != 0;
}
