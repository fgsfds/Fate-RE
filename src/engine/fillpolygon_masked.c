/* Set up masked and translucent polygon spans and advance scanlines. */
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
    Dword minimum_y, edge_begin_y, maximum_y, next_u, next_v, next_column;
    Dword span_length, spans_left, plane_end, row, prior_u, prior_v, samples;
    Dword ascending_samples, v_step, u_step, last_plane, row_destination;
    Dword span_right, span_left, texture_u, column;
} PolygonMaskedFrame;

extern volatile Dword asm1, asm2, transarea, globalposx, globalposy;
extern const volatile Dword ylookup[], chainplace, frameplace, globalbufplc, globalx1, globaly2;
extern const volatile unsigned char chainstat;
extern void mhline(Dword, Dword, Dword, Dword, Dword, Dword);
extern void thline(Dword, Dword, Dword, Dword, Dword, Dword);
#pragma aux mhline parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
#pragma aux thline parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

int fill_polygon_masked_is_planar(void)
{
    return chainstat != 0;
}

int fill_polygon_planar_masked_has_fewer_planes(void)
{
    volatile PolygonMaskedFrame frame;
    edi(chainplace);
    ebx(from_ecx());
    frame.u_step = from_ecx();
    frame.v_step = from_esi();
    eax(*(const volatile Dword *)((const volatile unsigned char *)ylookup + from_eax()));
    ebx(from_ebx() << 2);
    eax(from_eax() + from_edi());
    asm1 = from_ebx();
    frame.row_destination = from_eax();
    eax(frame.span_left);
    ebx(from_esi());
    eax(from_eax() + 3);
    ebx(from_ebx() << 2);
    frame.last_plane = from_eax();
    eax(frame.span_right);
    edx(frame.last_plane);
    asm2 = from_ebx();
    return (Coord)from_eax() < (Coord)from_edx();
}

void fill_polygon_planar_masked_cap_planes(void)
{
    volatile PolygonMaskedFrame frame;
    frame.last_plane = from_eax();
}

void fill_polygon_restore_masked_steps(void)
{
    volatile PolygonMaskedFrame frame;
    eax(frame.u_step);
    asm1 = from_eax();
    eax(frame.v_step);
}

void fill_polygon_add_planar_translucent_width(void)
{
    volatile PolygonMaskedFrame frame;
    eax(frame.span_right);
    ebx(frame.span_left);
    ecx(transarea);
    eax(from_eax() - from_ebx());
    ecx(from_ecx() + from_eax());
    transarea = from_ecx();
}

int fill_polygon_packed_uses_masking(void)
{
    volatile PolygonMaskedFrame frame;
    ecx(frame.span_left);
    eax(*(const volatile Dword *)((const volatile unsigned char *)ylookup + from_eax()));
    eax(from_eax() + from_ecx());
    ecx(frameplace);
    ecx(from_ecx() + from_eax());
    frame.row_destination = from_ecx();
    ecx(frame.span_length);
    ecx(from_ecx() << 16);
    return from_ebx() == 1;
}

void fill_polygon_draw_masked_packed(void)
{
    volatile PolygonMaskedFrame frame;
    edi(frame.row_destination);
    ebx(frame.texture_u);
    eax(globalbufplc);
    esi(from_ebp());
    edx(0);
    mhline(from_eax(), from_ebx(), from_ecx(), from_edx(), from_esi(), from_edi());
}

void fill_polygon_draw_translucent_packed(void)
{
    volatile PolygonMaskedFrame frame;
    edi(frame.row_destination);
    ebx(frame.texture_u);
    eax(globalbufplc);
    esi(from_ebp());
    edx(0);
    thline(from_eax(), from_ebx(), from_ecx(), from_edx(), from_esi(), from_edi());
    eax(frame.span_length);
    transarea += from_eax();
}

void fill_polygon_consume_span(void)
{
    volatile PolygonMaskedFrame frame;
    --frame.spans_left;
}

#pragma aux fill_polygon_remaining_span_count value [ebp];
Dword fill_polygon_remaining_span_count(void)
{
    volatile PolygonMaskedFrame frame;
    return frame.spans_left;
}

int fill_polygon_more_span_pairs(void)
{
    return (Coord)from_ebp() >= 0;
}

int fill_polygon_next_scanline(void)
{
    volatile PolygonMaskedFrame frame;
    ecx(frame.samples);
    esi(frame.row);
    eax(globalx1);
    edx(globalposx);
    ebx(globalposy);
    ecx(from_ecx() + 84);
    esi(from_esi() + 1);
    edx(from_edx() + from_eax());
    eax(globaly2);
    globalposx = from_edx();
    frame.samples = from_ecx();
    ebx(from_ebx() + from_eax());
    frame.row = from_esi();
    globalposy = from_ebx();
    eax(frame.row);
    return (Coord)from_eax() <= (Coord)frame.maximum_y;
}
