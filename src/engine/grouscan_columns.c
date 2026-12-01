/* Set up and advance the sloped-plane raster column. */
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
    Dword last_column, first_column, scratch08, scratch0c, destination_step, destination;
    Dword workspace[8];
    Dword column_height, column_base, top, bottom, column, shade_addresses;
} SlopeRasterFrame;

extern volatile Dword globalx2, globaly2, globalzd, asm3, slope_raster_x, slope_raster_y;
extern volatile Dword slope_raster_depth, slope_raster_depth_step;
extern volatile Dword slope_reciprocal_scratch;
extern const volatile Dword globalx1, globaly1, slope_view_axis_x, slope_view_axis_y;
extern const volatile Dword viewoffset, chainplace, frameplace, row_offset[], reciptable[];
extern const volatile unsigned char chainstat, pow2char[];
extern unsigned char cl(unsigned char), from_cl(void);
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];
extern int outp(unsigned port, int value);
#pragma intrinsic(outp);
extern void slopevlin(Dword, Dword, Dword, Dword, Dword, Dword);
extern void faketimerhandler(void);
#pragma aux slopevlin parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
#pragma aux faketimerhandler modify exact [eax ebx ecx edx esi edi];

void slope_column_step_inputs(void)
{
    volatile SlopeRasterFrame frame;
    eax(globalx2);
    eax((Coord)from_eax() >> 10);
    slope_raster_x = from_eax();
    eax(globaly2);
    eax((Coord)from_eax() >> 10);
    ebx(globalzd);
    slope_raster_y = from_eax();
    eax(frame.bottom);
}

int slope_column_uses_planar_output(void)
{
    volatile SlopeRasterFrame frame;
    edx(slope_raster_depth);
    edx((Coord)from_edx() >> 6);
    eax(from_eax() + from_edx());
    ecx(frame.top);
    asm3 = from_eax();
    eax(frame.bottom);
    esi(frame.bottom);
    eax(from_eax() - from_ecx());
    esi(from_esi() << 2);
    eax(from_eax() + 1);
    cl(chainstat);
    frame.column_height = from_eax();
    return from_cl() != 0;
}

void slope_select_column_plane(void)
{
    volatile SlopeRasterFrame frame;
    eax(frame.column);
    eax(from_eax() + viewoffset);
    eax(from_eax() & 3);
    al(pow2char[from_eax()]);
    edx(0x3c5);
    eax(from_eax() & 255);
    outp(from_edx(), from_eax());
}

void slope_reciprocal_input(void)
{
    eax(asm3);
    edi(globaly1);
    eax((Coord)from_eax() >> 3);
    edx(globalx1);
    slope_reciprocal_scratch = from_eax();
}

void slope_reciprocal_unpack_exponent(void)
{
    eax(slope_reciprocal_scratch);
    ecx(from_eax());
    eax(from_eax() & 0x7ff000);
    eax(from_eax() >> 10);
    ecx(from_ecx() - 0x3f800000);
    ecx(from_ecx() >> 23);
    eax(*(const volatile Dword *)((const volatile unsigned char *)reciptable + from_eax()));
    eax((Coord)from_eax() >> (from_ecx() & 31));
    eax(from_eax() ^ from_ebx());
}

void slope_planar_column_address(void)
{
    volatile SlopeRasterFrame frame;
    ebx(frame.column);
    ebx(from_ebx() + viewoffset);
    ebx((Coord)from_ebx() >> 2);
    ebx(from_ebx() + *(const volatile Dword *)((const volatile unsigned char *)row_offset + from_esi()));
    ecx(chainplace);
}

void slope_packed_column_address(void)
{
    volatile SlopeRasterFrame frame;
    ebx(*(const volatile Dword *)((const volatile unsigned char *)row_offset + from_esi()));
    esi(frame.column);
    ecx(frameplace);
    ebx(from_ebx() + from_esi());
    ebx(from_ebx() + from_ecx());
    ecx(viewoffset);
}

int slope_draw_column_and_test_timer(void)
{
    volatile SlopeRasterFrame frame;
    esi(from_edx());
    ecx(from_ecx() + from_ebx());
    edx(frame.column_height);
    frame.destination = from_ecx();
    ebx(from_eax());
    ecx(frame.shade_addresses);
    eax(frame.destination);
    slopevlin(from_eax(), from_ebx(), from_ecx(), from_edx(), from_esi(), from_edi());
    return !(frame.column & 15);
}
void slope_tick_column_timer(void) { faketimerhandler(); }

void slope_increment_column_setup(void)
{
    volatile SlopeRasterFrame frame;
    edi(frame.column_base);
    eax(slope_view_axis_x);
    ebx(globalx2);
    ecx(globaly2);
    ebx(from_ebx() + from_eax());
    eax(slope_view_axis_y);
    esi(slope_raster_depth);
    ecx(from_ecx() + from_eax());
    eax(slope_raster_depth_step);
    globalx2 = from_ebx();
    esi(from_esi() + from_eax());
    eax(frame.destination_step);
    globaly2 = from_ecx();
    edi(from_edi() + from_eax());
    eax(frame.column);
    slope_raster_depth = from_esi();
    eax(from_eax() + 1);
    frame.column_base = from_edi();
}
int slope_raster_has_more_columns(void)
{
    volatile SlopeRasterFrame frame;
    frame.column = from_eax();
    eax(frame.column);
    return (Coord)from_eax() <= (Coord)frame.last_column;
}
