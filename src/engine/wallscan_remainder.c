/* Prepare the opaque renderer's final column and planar pass continuation.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    long top;
    unsigned char before_bottom[12];
    long bottom;
    unsigned char before_first[12];
    long first;
    unsigned char before_lower[0x1c];
    const volatile short *lower;
    long step;
    Dword destination;
    unsigned char before_column[4];
    long column, width;
    unsigned char before_last_lane[4];
    unsigned char last_lane, before_lane[3], lane, trailing[3];
    unsigned char saved_registers_and_return[0x14];
    const volatile long *texture_x;
} OpaqueWallFrame;

extern const volatile long globvis, globalshade, globalxpanning, globalzd;
extern volatile Dword raster_texture_offset, raster_increment, raster_position;
extern const unsigned char *volatile raster_palette;
extern const unsigned char *const volatile waloff[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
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
extern unsigned char in_al(unsigned char), in_cl(unsigned char), from_cl(void);
#pragma aux in_al = "" parm [al] value [al] modify exact [];
#pragma aux in_cl = "" parm [cl] value [cl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];
extern void end_frame(volatile OpaqueWallFrame *);
#pragma aux end_frame = "" parm [edi] modify exact [];

void save_opaque_remainder_top(void)
{
    volatile OpaqueWallFrame frame;
    end_frame(&frame);
    frame.top = rax();
}

void load_opaque_remainder_lower(void)
{
    volatile OpaqueWallFrame frame;
    end_frame(&frame);
    ebx((Dword)frame.lower);
}

void stage_opaque_remainder_depth(void)
{
    Dword offset = ecx(rcx() << 2);
    ebx(globvis);
    eax(*(const volatile long *)(rax() + offset));
    esi(globalshade);
}

void load_opaque_texture_columns(void)
{
    volatile OpaqueWallFrame frame;
    end_frame(&frame);
    edi((Dword)frame.texture_x);
}

void apply_opaque_remainder_palette(void)
{
    ecx(rcx() + rdi());
    raster_palette = (const unsigned char *)rdx();
}

#pragma aux load_opaque_remainder_panning value [ebp];
long load_opaque_remainder_panning(void)
{
    return globalxpanning;
}

void save_opaque_remainder_texture_x(void)
{
    volatile OpaqueWallFrame frame;
    Dword x;
    end_frame(&frame);
    x = eax(*(const volatile long *)rcx());
    x = eax(x + rbp());
    edx(frame.width);
    raster_texture_offset = x;
}

void load_opaque_remainder_divisor(void)
{
    volatile OpaqueWallFrame frame;
    end_frame(&frame);
    esi(frame.width);
}

#pragma aux opaque_remainder_subtract_horizon parm [eax];
Dword opaque_remainder_subtract_horizon(Dword top)
{
    return top - rsi();
}

void prepare_opaque_remainder_draw(void)
{
    volatile OpaqueWallFrame frame;
    Dword bottom, top;
    end_frame(&frame);
    bottom = ecx(frame.bottom);
    top = esi(frame.top);
    edi(frame.destination);
    bottom = ecx(bottom - top);
    eax(globalzd);
    ecx(bottom - 1);
}

#pragma aux load_opaque_remainder_step value [ebp];
Dword load_opaque_remainder_step(void)
{
    return raster_increment;
}

void stage_opaque_remainder_raster(void)
{
    Dword x = eax(rax() + rbx());
    ebx((Dword)raster_palette);
    esi(x);
}

void advance_opaque_remainder(void)
{
    volatile OpaqueWallFrame frame;
    Dword step, column;
    end_frame(&frame);
    step = eax(frame.step);
    column = edi(frame.column);
    edi(column + step);
}

#pragma aux advance_opaque_destination value [ebp];
Dword advance_opaque_destination(void)
{
    return rbp() + 1;
}

void save_opaque_remainder_location(void)
{
    volatile OpaqueWallFrame frame;
    end_frame(&frame);
    frame.column = rdi();
    frame.destination = rbp();
}

void load_opaque_plane_bit(void)
{
    volatile OpaqueWallFrame frame;
    end_frame(&frame);
    in_cl(frame.lane);
}

Dword advance_opaque_plane_bit(void)
{
    volatile OpaqueWallFrame frame;
    unsigned char next;
    end_frame(&frame);
    next = in_cl(from_cl() * 2);
    in_al(next);
    frame.lane = next;
    return rax();
}

void load_opaque_plane_first_column(void)
{
    volatile OpaqueWallFrame frame;
    end_frame(&frame);
    ebx(frame.first);
    in_al(frame.lane);
    ebx(rbx() + 1);
}

int is_opaque_last_plane(void)
{
    volatile OpaqueWallFrame frame;
    end_frame(&frame);
    return in_al(frame.lane) == frame.last_lane;
}

extern void faketimerhandler(void);
#pragma aux faketimerhandler modify exact [eax];

/* A private compiler context for the shared return frame. */
typedef struct {
    unsigned char before_last[0x28];
    long last;
    unsigned char before_height[0x20];
    long height;
    unsigned char trailing[0x14];
} OpaqueReturnFrame;

extern const volatile long viewport_height;
extern void opaque_return_frame(volatile OpaqueReturnFrame *);
#pragma aux opaque_return_frame = "" parm [edi] modify exact [];
extern void loadtile(long);
#pragma aux loadtile parm [eax] modify exact [eax ebx ecx edx esi edi];

#pragma aux release_opaque_scan_frame parm [] routine modify exact [eax ebx ecx edx];
void release_opaque_scan_frame(long tile, long last)
{
    volatile OpaqueReturnFrame frame;
    long height;
    opaque_return_frame(&frame);
    frame.last = last;
    height = viewport_height;
    loadtile(tile);
    frame.height = height;
    faketimerhandler();
}
