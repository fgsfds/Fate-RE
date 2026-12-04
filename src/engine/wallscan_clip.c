/* Use the opaque renderer's signed clip rows before drawing each span.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    long top[4], bottom[4];
    long first, distance, last;
    unsigned char before_upper[0x10];
    const volatile short *upper, *lower;
    long step;
    Dword destination;
    unsigned char before_column[4];
    long column;
    unsigned char before_hidden[4];
    unsigned char hidden, trailing[0xb];
} OpaqueWallFrame;

extern const volatile short upper_plane_edge[], lower_clip_edge[];
extern const volatile Dword frameplace, viewoffset;
extern const volatile unsigned char pow2char[];
extern Dword eax(Dword), ebx(Dword), edx(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern short in_dx(short), in_si(short), in_di(short), in_cx(short);
#pragma aux in_dx = "" parm [dx] value [dx] modify exact [];
#pragma aux in_si = "" parm [si] value [si] modify exact [];
#pragma aux in_di = "" parm [di] value [di] modify exact [];
#pragma aux in_cx = "" parm [cx] value [cx] modify exact [];
extern unsigned char in_dh(unsigned char), in_al(unsigned char), from_bl(void);
#pragma aux in_dh = "" parm [dh] value [dh] modify exact [];
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];
extern void wall_frame(volatile OpaqueWallFrame *);
#pragma aux wall_frame = "" parm [ecx] modify exact [];

void reset_opaque_clip_column(void)
{
    volatile OpaqueWallFrame frame;
    long first;
    wall_frame(&frame);
    first = eax(frame.first);
    frame.column = first;
}

#pragma aux opaque_viewport_column_open parm [eax];
int opaque_viewport_column_open(long column)
{
    short upper = in_dx(upper_plane_edge[column]);
    return upper <= lower_clip_edge[column];
}

#pragma aux opaque_clip_column_in_range parm [eax];
int opaque_clip_column_in_range(long column)
{
    volatile OpaqueWallFrame frame;
    wall_frame(&frame);
    return column <= frame.last;
}

#pragma aux locate_opaque_linear_column parm [eax];
Dword locate_opaque_linear_column(Dword column)
{
    Dword base = ebx(frameplace);
    edx(viewoffset);
    return column + base;
}

#define CLIP_OPAQUE_ROW(name, edge, reg, relation) \
int name(void) \
{ \
    Dword index = from_eax(); \
    Dword pointer = ebx(from_ebx() + index); \
    short bound = reg(*(const volatile short *)((const volatile unsigned char *)(edge) + index)); \
    short clip = in_dx(*(const volatile short *)pointer); \
    return clip relation bound; \
}

CLIP_OPAQUE_ROW(opaque_single_top, upper_plane_edge, in_si, <=)
CLIP_OPAQUE_ROW(opaque_single_bottom, lower_clip_edge, in_di, >=)
CLIP_OPAQUE_ROW(opaque_remaining_top, upper_plane_edge, in_cx, <=)
CLIP_OPAQUE_ROW(opaque_remaining_bottom, lower_clip_edge, in_si, >=)

#pragma aux sign_opaque_clip_row parm [eax];
long sign_opaque_clip_row(long row)
{
    return (short)row;
}

#pragma aux save_single_opaque_bottom parm [eax];
int save_single_opaque_bottom(long bottom)
{
    volatile OpaqueWallFrame frame;
    wall_frame(&frame);
    frame.bottom[0] = bottom;
    return bottom <= (long)from_ebp();
}

#pragma aux first_opaque_group_column parm [esi] [ecx] value [edi];
Dword first_opaque_group_column(Dword column, Dword distance)
{
    return column + distance;
}

void reset_opaque_group_mask(void)
{
    volatile OpaqueWallFrame frame;
    wall_frame(&frame);
    frame.hidden = from_bl();
    ebx(3);
}

#pragma aux opaque_group_row_pointer value [ebp];
Dword opaque_group_row_pointer(void)
{
    Dword offset = eax(from_edi() * 2);
    return from_ebp() + offset;
}

#pragma aux move_opaque_group_row_pointer value [ebp];
Dword move_opaque_group_row_pointer(void)
{
    return from_ebp() + from_eax();
}

#define READ_OPAQUE_GROUP_ROW(name, reg, edge, relation) \
int name(void) \
{ \
    Dword offset = from_eax(); \
    short bound = reg(*(const volatile short *)((const volatile unsigned char *)(edge) + offset)); \
    short row = in_dx(*(const volatile short *)from_ebp()); \
    return row relation bound; \
}

READ_OPAQUE_GROUP_ROW(read_opaque_group_top, in_cx, upper_plane_edge, <=)
READ_OPAQUE_GROUP_ROW(read_opaque_group_bottom, in_si, lower_clip_edge, >=)

#pragma aux stage_group_clip_row parm [eax] value [ebp];
long stage_group_clip_row(long row)
{
    return (short)row;
}

void mark_opaque_group_lane_hidden(void)
{
    volatile OpaqueWallFrame frame;
    unsigned char hidden, bit;
    wall_frame(&frame);
    hidden = in_dh(frame.hidden);
    bit = in_al(pow2char[from_ebx()]);
    frame.hidden = in_dh(hidden + bit);
}

int opaque_group_has_lanes(void)
{
    return (long)from_ebx() >= 0;
}
