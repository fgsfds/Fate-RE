/* Find a containing sector or the sector with the closest vertical bound.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    long hit_y, hit_x, goal_y, goal_x, result;
    volatile short *sector;
    volatile long *z, *y;
    long original_y_vector, original_x_vector;
    long hit_line, traces_left;
    unsigned char before_vectors[16];
    long x_vector, y_vector, wall_distance, ceiling_distance, floor_distance;
    unsigned char wall_mask;
} ClipMoveFrame;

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



extern long inside(long x, long y, long sector);
#pragma aux inside parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx edx];
extern long getceilzofslope(long sector, long x, long y);
#pragma aux getceilzofslope parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx edx];
extern long getflorzofslope(long sector, long x, long y);
#pragma aux getflorzofslope parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx edx];

extern const volatile unsigned short clipmove_ceiling_flags[], clipmove_floor_flags[];
extern const volatile long clipmove_ceiling_z[], clipmove_floor_z[];
extern short from_cx(void), from_dx(void), dx(short);
extern unsigned char dh(unsigned char), dl(unsigned char), from_dl(void);
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];

void prepare_clip_inside_y(void)
{
    volatile ClipMoveFrame frame;
    edx((Dword)frame.y);
}

#pragma aux clip_sector_index value [ebp];
Dword clip_sector_index(void)
{
    return from_cx();
}

int clip_fallback_sector_contains_position(void)
{
    eax(*(volatile long *)from_edi());
    ebx(from_ebp());
    return inside(from_eax(), *(volatile long *)from_edx(), from_ebx()) == 1;
}

int clip_ceiling_is_sloped(void)
{
    Dword offset = eax(from_ecx());
    offset = eax(offset << 2);
    offset = eax(offset + from_ecx());
    offset = eax(offset << 3);
    dx(*(const volatile short *)((const volatile char *)clipmove_ceiling_flags + offset));
    dh(0);
    dl(from_dl() & 2);
    return (long)edx(from_dx()) != 0;
}

void clip_sloped_ceiling_z(void)
{
    volatile ClipMoveFrame frame;
    volatile long *y = (volatile long *)ebx((Dword)frame.y);
    Dword sector = eax(from_ebp());
    Dword x = edx(*(volatile long *)from_edi());
    getceilzofslope(sector, x, *y);
}

void clip_sloped_ceiling_distance(void)
{
    volatile ClipMoveFrame frame;
    volatile long *z = (volatile long *)edx((Dword)frame.z);
    ebx(*z);
    eax(from_eax() - from_ebx());
    ebx(from_eax());
}

void clip_flat_ceiling_distance(void)
{
    volatile ClipMoveFrame frame;
    Dword limit = ebx(*(const volatile long *)((const volatile char *)clipmove_ceiling_z + from_eax()));
    volatile long *z = (volatile long *)eax((Dword)frame.z);
    ebx(limit - *z);
}

int clip_position_below_ceiling(void)
{
    return (long)from_ebx() <= 0;
}

int clip_sector_is_farther(void)
{
    return (long)from_ebx() >= (long)from_esi();
}

int clip_floor_is_sloped(void)
{
    Dword offset = eax(from_ecx());
    offset = eax(offset << 2);
    offset = eax(offset + from_ecx());
    offset = eax(offset << 3);
    dx(*(const volatile short *)((const volatile char *)clipmove_floor_flags + offset));
    dh(0);
    dl(from_dl() & 2);
    return (long)edx(from_dx()) != 0;
}

void clip_sloped_floor_z(void)
{
    volatile ClipMoveFrame frame;
    volatile long *y = (volatile long *)ebx((Dword)frame.y);
    Dword sector = eax(from_cx());
    Dword x = edx(*(volatile long *)from_edi());
    getflorzofslope(sector, x, *y);
}

void clip_sloped_floor_distance(void)
{
    volatile ClipMoveFrame frame;
    volatile long *z = (volatile long *)ebx((Dword)frame.z);
    ebx(*z);
    ebx(from_ebx() - from_eax());
}

void prepare_flat_floor_z(void)
{
    volatile ClipMoveFrame frame;
    ebx((Dword)frame.z);
}

#pragma aux clip_flat_floor_z value [ebp];
Dword clip_flat_floor_z(void)
{
    return *(const volatile long *)((const volatile char *)clipmove_floor_z + from_eax());
}

void clip_flat_floor_distance(void)
{
    ebx(*(volatile long *)from_ebx());
    ebx(from_ebx() - from_ebp());
}

int clip_position_below_floor(void)
{
    return (long)from_ebx() > 0;
}

void choose_clip_containing_sector(void)
{
    volatile ClipMoveFrame frame;
    volatile short *sector = (volatile short *)eax((Dword)frame.sector);
    *sector = from_cx();
}

void choose_closest_clip_sector(void)
{
    volatile ClipMoveFrame frame;
    volatile short *sector = (volatile short *)eax((Dword)frame.sector);
    esi(from_ebx());
    *sector = from_cx();
}

int clip_previous_sector_exists(void)
{
    ecx(from_ecx() - 1);
    return (long)from_ecx() >= 0;
}

long clip_move_hit_result(void)
{
    volatile ClipMoveFrame frame;
    return frame.result;
}
