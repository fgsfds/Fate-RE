/* Reject walls facing away from the movement origin and classify wall masks.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SectorWord;
typedef struct {
    Dword z, y, x;
    unsigned char before_cross_x[0x14];
    Dword cross_x, cross_y, before_max_x;
    Dword max_x;
    Dword before_wall_end;
    Dword wall_end, sector_cursor, delta_y, delta_x;
    Dword min_y, min_x, max_y, mid_y, mid_x, radius, wall_delta_y;
    Dword before_endpoint;
    Dword end_y, end_x, wall_index, start_y, start_x;
    Dword after_endpoints;
    unsigned char blocks;
    unsigned char before_arguments[0x13];
    Dword goal_y;
    SectorWord first_sector;
    Dword wall_distance;
    unsigned char before_mode[8];
    unsigned char mode;
} ClipLinesFrame;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
extern Dword from_esi(void), from_edi(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern short from_ax(void);
#pragma aux from_ax = "" value [ax] modify exact [];

extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];




extern Dword from_edx(void);
#pragma aux from_edx = "" value [edx] modify exact [];
extern short di(short), from_di(void), ax(short);
extern unsigned char cl(unsigned char), from_cl(void), al(unsigned char), from_al(void), ah(unsigned char);
#pragma aux di = "" parm [di] value [di] modify exact [];
#pragma aux from_di = "" value [di] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];

#pragma aux load_clip_wall_end_x value [ebp];
Dword load_clip_wall_end_x(void)
{
    volatile ClipLinesFrame frame;
    return frame.end_x;
}

void load_clip_wall_start(void)
{
    volatile ClipLinesFrame frame;
    ebx(frame.start_x);
    ecx(frame.start_y);
    edx(frame.y);
}

#pragma aux clip_wall_delta_x value [ebp];
Dword clip_wall_delta_x(void)
{
    return from_ebp() - from_ebx();
}

int clip_wall_faces_origin(void)
{
    volatile ClipLinesFrame frame;
    Dword first, second;
    first = edx(from_edx() - from_ecx());
    first = edx(first * from_ebp());
    second = eax(frame.end_y);
    second = eax(second - from_ecx());
    frame.wall_delta_y = second;
    second = eax(frame.x);
    ecx(frame.wall_delta_y);
    second = eax(second - from_ebx());
    second = eax(second * from_ecx());
    return (long)first >= (long)second;
}

int clip_wall_delta_x_is_positive(void)
{
    return (long)from_ebp() > 0;
}

void clip_wall_y_offset_from_top(void)
{
    volatile ClipLinesFrame frame;
    Dword boundary = eax(frame.min_y);
    eax(boundary - frame.start_y);
    edx(from_ebp());
}

void clip_wall_y_offset_from_bottom(void)
{
    volatile ClipLinesFrame frame;
    Dword boundary = eax(frame.max_y);
    Dword start = edi(frame.start_y);
    edx(from_ebp());
    eax(boundary - start);
}

int save_clip_wall_cross_y(void)
{
    volatile ClipLinesFrame frame;
    frame.cross_y = edx(from_edx() * from_eax());
    return (long)ebx(frame.wall_delta_y) > 0;
}

void clip_wall_x_offset_from_right(void)
{
    volatile ClipLinesFrame frame;
    Dword boundary = eax(frame.max_x);
    Dword start = edi(frame.start_x);
    edx(from_ebx());
    eax(boundary - start);
}

void clip_wall_x_offset_from_left(void)
{
    volatile ClipLinesFrame frame;
    Dword boundary = eax(frame.min_x);
    Dword start = ecx(frame.start_x);
    edx(from_ebx());
    eax(boundary - start);
}

int clip_wall_crosses_box(void)
{
    volatile ClipLinesFrame frame;
    Dword cross_y;
    frame.cross_x = edx(from_edx() * from_eax());
    cross_y = eax(frame.cross_y);
    return (long)cross_y < (long)frame.cross_x;
}

int init_clip_wall_mask(void)
{
    volatile ClipLinesFrame frame;
    const volatile short *wall = (const volatile short *)from_esi();
    cl(0);
    di(wall[6]);
    frame.blocks = from_cl();
    return from_di() < 0;
}

void set_clip_wall_blocked(void)
{
    volatile ClipLinesFrame frame;
    frame.blocks = 1;
}

int clip_wall_mode_is_zero(void)
{
    volatile ClipLinesFrame frame;
    return frame.mode == 0;
}

int normal_clip_wall_is_solid(void)
{
    const volatile short *wall = (const volatile short *)from_esi();
    ax(wall[7]);
    ah(0);
    al(from_al() & 1);
    return eax(from_ax()) != 0;
}

int clip_wall_mode_is_one(void)
{
    volatile ClipLinesFrame frame;
    eax(0);
    al(frame.mode);
    return from_eax() == 1;
}

int alternate_clip_wall_is_solid(void)
{
    const volatile short *wall = (const volatile short *)from_esi();
    ax(wall[7]);
    ah(0);
    al(from_al() & 0x40);
    return eax(from_ax()) != 0;
}
