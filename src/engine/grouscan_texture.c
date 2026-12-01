/* Apply sloped-plane texture orientation, scale, and panning. */
typedef unsigned long Dword;
typedef long Coord;
extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern unsigned char al(unsigned char);
#pragma aux al = "" parm [al] value [al] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
extern Dword from_esi(void), from_edi(void), from_ebp(void);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];

typedef struct {
    Dword last_column, first_column, work08, work0c, work10, work14, work18, work1c;
    Dword work20, wall_dy, plane_depth, wall_dx, wall_pointer, x_shift;
    Dword work38, work3c, work40, work44, work48, work4c, work50, y_shift, work58, work5c, work60;
    unsigned char floor;
} SlopeTextureFrame;

extern volatile Dword slope_view_axis_x, slope_view_axis_y, globalx1, globaly1, globalx2, globaly2;
extern const volatile Dword globalposx, globalposy, globalposz;
extern const volatile unsigned char slope_orientation, picsiz[];
extern const volatile short globalpicnum;
extern unsigned char ah(unsigned char), dl(unsigned char), cl(unsigned char);
extern unsigned char from_ah(void), from_dl(void), from_cl(void), from_al(void);
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];

int slope_texture_swaps_axes(void) { return (slope_orientation & 4) != 0; }
int slope_texture_flips_x(void) { return (slope_orientation & 16) != 0; }
int slope_texture_flips_y(void) { return (slope_orientation & 32) != 0; }

void slope_swap_texture_axes(void)
{
    volatile SlopeTextureFrame frame;
    eax(slope_view_axis_x);
    frame.x_shift = from_eax();
    eax(slope_view_axis_y);
    slope_view_axis_x = from_eax();
    edi(from_eax());
    eax(frame.x_shift);
    slope_view_axis_y = from_eax();
    eax(0UL - from_eax());
    slope_view_axis_y = from_eax();
    eax(globalx1);
    frame.x_shift = from_eax();
    eax(globaly1);
    globalx1 = from_eax();
    eax(frame.x_shift);
    globaly1 = from_eax();
    eax(globalx2);
    edi(0UL - from_edi());
    frame.x_shift = from_eax();
    eax(globaly2);
    slope_view_axis_x = from_edi();
    globalx2 = from_eax();
    edx(from_eax());
    eax(frame.x_shift);
    edx(0UL - from_edx());
    ebx(from_eax());
    globaly2 = from_eax();
    ebx(0UL - from_ebx());
    globalx2 = from_edx();
    globaly2 = from_ebx();
}
void slope_flip_texture_x(void)
{
    ecx(globalx1);
    esi(globalx2);
    edi(slope_view_axis_x);
    ecx(0UL - from_ecx());
    esi(0UL - from_esi());
    edi(0UL - from_edi());
    globalx1 = from_ecx();
    globalx2 = from_esi();
    slope_view_axis_x = from_edi();
}
void slope_flip_texture_y(void)
{
    eax(globaly1);
    edx(globaly2);
    ebx(slope_view_axis_y);
    eax(0UL - from_eax());
    edx(0UL - from_edx());
    ebx(0UL - from_ebx());
    globaly1 = from_eax();
    globaly2 = from_edx();
    slope_view_axis_y = from_ebx();
}

void slope_texture_depth_inputs(void)
{
    volatile SlopeTextureFrame frame;
    eax(frame.plane_depth);
    edx(frame.wall_pointer);
    ecx(globalposz);
    edi(globalposx);
    esi(*(const volatile Dword *)from_edx());
    eax(from_eax() - from_ecx());
    ebx(*(const volatile Dword *)(from_edx() + 4));
    ecx(from_eax());
    edi(from_edi() - from_esi());
    eax(globalposy);
    esi(frame.wall_dy);
    eax(from_eax() - from_ebx());
    esi(0UL - from_esi());
    ebx(from_eax());
    eax(frame.wall_dx);
    ecx(from_ecx() << 8);
}
void slope_record_texture_depth(void)
{
    volatile SlopeTextureFrame frame;
    eax(from_eax() + from_ecx());
    frame.plane_depth = from_eax();
    ebx(frame.plane_depth);
    eax(globalx2);
}
void slope_record_scaled_texture_x(void)
{
    globalx2 = from_eax();
    eax(slope_view_axis_x);
}
void slope_record_scaled_x_step(void)
{
    slope_view_axis_x = from_eax();
    ebx(0UL - from_ebx());
    eax(globaly2);
}
void slope_record_scaled_texture_y(void)
{
    globaly2 = from_eax();
    eax(slope_view_axis_y);
}
void slope_record_scaled_y_step(void) { slope_view_axis_y = from_eax(); }

int slope_enlarge_texture_axes(void)
{
    volatile SlopeTextureFrame frame;
    eax(globalpicnum);
    dl(picsiz[from_eax()]);
    dl(from_dl() & 15);
    ebx(8);
    edx(from_edx() & 255);
    ebx(from_ebx() - from_edx());
    al(picsiz[from_eax()]);
    frame.x_shift = from_ebx();
    eax(from_eax() & 255);
    edx(8);
    eax((Coord)from_eax() >> 4);
    edx(from_edx() - from_eax());
    ah(slope_orientation);
    frame.y_shift = from_edx();
    return (from_ah() & 8) != 0;
}
void slope_increase_texture_axis_shifts(void)
{
    volatile SlopeTextureFrame frame;
    ecx(from_ebx() + 1);
    esi(from_edx() + 1);
    frame.x_shift = from_ecx();
    frame.y_shift = from_esi();
}

int slope_apply_texture_axis_shifts(void)
{
    volatile SlopeTextureFrame frame;
    ecx(frame.x_shift);
    edi(globalx1);
    eax(globalx2);
    edx(slope_view_axis_x);
    ebx(globaly1);
    ecx(from_ecx() + 12);
    esi(globaly2);
    edi(from_edi() << (from_ecx() & 31));
    cl((unsigned char)frame.x_shift);
    globalx1 = from_edi();
    edi(slope_view_axis_y);
    eax(from_eax() << (from_ecx() & 31));
    edx(from_edx() << (from_ecx() & 31));
    ecx(frame.y_shift);
    globalx2 = from_eax();
    slope_view_axis_x = from_edx();
    ecx(from_ecx() + 12);
    dl(frame.floor);
    ebx(from_ebx() << (from_ecx() & 31));
    cl((unsigned char)frame.y_shift);
    globaly1 = from_ebx();
    esi(from_esi() << (from_ecx() & 31));
    edi(from_edi() << (from_ecx() & 31));
    globaly2 = from_esi();
    slope_view_axis_y = from_edi();
    return from_dl() != 0;
}
void slope_apply_ceiling_panning(void)
{
    const volatile unsigned char *sector = (const volatile unsigned char *)from_ebp();
    eax(0);
    al(sector[22]);
    ecx(globalx1);
    eax(from_eax() << 24);
    ecx(from_ecx() + from_eax());
    globalx1 = from_ecx();
    eax(0);
    al(sector[23]);
    eax(from_eax() << 24);
    esi(from_ebx() + from_eax());
    globaly1 = from_esi();
}
void slope_apply_floor_panning(void)
{
    const volatile unsigned char *sector = (const volatile unsigned char *)from_ebp();
    eax(0);
    al(sector[30]);
    edx(globalx1);
    eax(from_eax() << 24);
    edx(from_edx() + from_eax());
    globalx1 = from_edx();
    eax(0);
    al(sector[31]);
    eax(from_eax() << 24);
    ebx(from_ebx() + from_eax());
    globaly1 = from_ebx();
}
