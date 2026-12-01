/* Draw masked and translucent polygon spans in planar mode. */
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

extern const volatile Dword globalbufplc;
extern const volatile unsigned char pow2char[], automap_texture_flags;
extern void mhline(Dword, Dword, Dword, Dword, Dword, Dword);
extern void mhlineskipmodify(Dword, Dword, Dword, Dword, Dword, Dword);
extern void thline(Dword, Dword, Dword, Dword, Dword, Dword);
extern void thlineskipmodify(Dword, Dword, Dword, Dword, Dword, Dword);
#pragma aux mhline parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
#pragma aux mhlineskipmodify parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
#pragma aux thline parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
#pragma aux thlineskipmodify parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

int fill_polygon_planar_dispatch_masked(void)
{
    volatile PolygonMaskedFrame frame;
    ebx(frame.span_left);
    ecx(frame.u_step);
    esi(frame.span_left);
    edx(frame.row_destination);
    eax(0);
    ebx(from_ebx() + 1);
    al(automap_texture_flags);
    frame.next_column = from_ebx();
    ebx(frame.v_step);
    edi(from_esi());
    ebx(from_ebx() + from_ebp());
    edi((Coord)from_edi() >> 2);
    frame.next_v = from_ebx();
    ebx(frame.texture_u);
    edi(from_edi() + from_edx());
    ebx(from_ebx() + from_ecx());
    ecx(frame.span_right);
    frame.next_u = from_ebx();
    ecx(from_ecx() - from_esi());
    ebx(from_esi());
    ecx((Coord)from_ecx() >> 2);
    ebx(from_ebx() & 3);
    ecx(from_ecx() << 16);
    return from_eax() == 1;
}

int fill_polygon_masked_check_first_plane(void)
{
    volatile PolygonMaskedFrame frame;
    edx(frame.last_plane);
    frame.column = from_esi();
    return (Coord)from_esi() <= (Coord)from_edx();
}

void fill_polygon_masked_first_plane_mask(void)
{
    volatile PolygonMaskedFrame frame;
    al(pow2char[from_ebx()]);
    edx(0x3c5);
    eax(from_eax() & 255);
    ebx(frame.texture_u);
}

void fill_polygon_draw_masked_first_plane(void)
{
    esi(from_ebp());
    eax(globalbufplc);
    edx(0);
    mhline(from_eax(), from_ebx(), from_ecx(), from_edx(), from_esi(), from_edi());
}

void fill_polygon_planar_start_column_walk(void)
{
    volatile PolygonMaskedFrame frame;
    eax(frame.next_u);
    frame.texture_u = from_eax();
    eax(frame.next_column);
}

#pragma aux fill_polygon_planar_read_second_v value [ebp];
Dword fill_polygon_planar_read_second_v(void)
{
    volatile PolygonMaskedFrame frame;
    return frame.next_v;
}

void fill_polygon_planar_store_second_column(void)
{
    volatile PolygonMaskedFrame frame;
    frame.column = from_eax();
}

int fill_polygon_planar_has_more_planes(void)
{
    volatile PolygonMaskedFrame frame;
    eax(frame.column);
    return (Coord)from_eax() <= (Coord)frame.last_plane;
}

void fill_polygon_masked_later_plane_mask(void)
{
    volatile PolygonMaskedFrame frame;
    eax(from_eax() & 3);
    al(pow2char[from_eax()]);
    edx(0x3c5);
    edi(frame.column);
    ecx(frame.span_right);
    eax(from_eax() & 255);
    ebx(frame.texture_u);
}

void fill_polygon_draw_masked_later_plane(void)
{
    volatile PolygonMaskedFrame frame;
    esi(from_ebp());
    eax(frame.row_destination);
    edi((Coord)from_edi() >> 2);
    edx(frame.column);
    edi(from_edi() + from_eax());
    ecx(from_ecx() - from_edx());
    eax(globalbufplc);
    ecx((Coord)from_ecx() >> 2);
    edx(0);
    ecx(from_ecx() << 16);
    mhlineskipmodify(from_eax(), from_ebx(), from_ecx(), from_edx(), from_esi(), from_edi());
}

void fill_polygon_planar_compute_next_column(void)
{
    volatile PolygonMaskedFrame frame;
    eax(frame.u_step);
    ebx(frame.texture_u);
    esi(frame.column);
    ecx(frame.v_step);
    esi(from_esi() + 1);
    ebx(from_ebx() + from_eax());
}

#pragma aux fill_polygon_planar_update_v value [ebp];
Dword fill_polygon_planar_update_v(void)
{
    return from_ebp() + from_ecx();
}

void fill_polygon_planar_store_advanced_column(void)
{
    volatile PolygonMaskedFrame frame;
    frame.texture_u = from_ebx();
    frame.column = from_esi();
}

void fill_polygon_select_vga_read_plane_register(void)
{
    eax(4);
    edx(0x3ce);
}

int fill_polygon_translucent_check_first_plane(void)
{
    volatile PolygonMaskedFrame frame;
    frame.column = from_esi();
    eax(from_esi());
    return (Coord)from_eax() <= (Coord)frame.last_plane;
}

void fill_polygon_translucent_first_plane_mask(void)
{
    al(pow2char[from_ebx()]);
    edx(0x3c5);
    eax(from_eax() & 255);
}

void fill_polygon_translucent_first_plane_index(void)
{
    edx(0x3cf);
    eax(from_ebx());
    esi(from_ebp());
}

void fill_polygon_draw_translucent_first_plane(void)
{
    volatile PolygonMaskedFrame frame;
    ebx(frame.texture_u);
    eax(globalbufplc);
    edx(0);
    thline(from_eax(), from_ebx(), from_ecx(), from_edx(), from_esi(), from_edi());
}

void fill_polygon_translucent_later_plane_mask(void)
{
    volatile PolygonMaskedFrame frame;
    ebx(from_eax());
    ebx(from_ebx() & 3);
    al(pow2char[from_ebx()]);
    edx(0x3c5);
    edi(frame.column);
    eax(from_eax() & 255);
    esi(frame.row_destination);
}

void fill_polygon_translucent_later_plane_index(void)
{
    volatile PolygonMaskedFrame frame;
    edx(0x3cf);
    eax(from_ebx());
    ecx(frame.span_right);
}

void fill_polygon_draw_translucent_later_plane(void)
{
    volatile PolygonMaskedFrame frame;
    edi((Coord)from_edi() >> 2);
    edx(frame.column);
    ebx(frame.texture_u);
    eax(globalbufplc);
    edi(from_edi() + from_esi());
    ecx(from_ecx() - from_edx());
    esi(from_ebp());
    ecx((Coord)from_ecx() >> 2);
    edx(0);
    ecx(from_ecx() << 16);
    thlineskipmodify(from_eax(), from_ebx(), from_ecx(), from_edx(), from_esi(), from_edi());
}

/* Watcom lowers the intrinsic to the VGA port write. */
extern int outp(unsigned port, int value);
#pragma intrinsic(outp);
void fill_polygon_program_vga_plane(void)
{
    outp(from_edx(), from_eax());
}
