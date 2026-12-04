/* Prepare and draw opaque polygon spans in packed and planar video modes. */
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
    Dword bounds[6];
    Dword span_length, spans_left, plane_end, row;
    Dword plane_v_step, plane_u_step, edge_state;
    Dword drawing_state[4];
    Dword row_destination;
    Coord span_right, span_left;
    Dword texture_u;
} PolygonPlaneFrame;

extern volatile Dword asm1, asm2;
extern const volatile Dword ylookup[], chainplace, frameplace, globalshade;
extern const volatile unsigned char chainstat, pow2char[];
extern void hlineasm4(Dword, Dword, Dword, Dword, Dword, Dword);
#pragma aux hlineasm4 parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

int fill_polygon_opaque_is_planar(void)
{
    return chainstat != 0;
}

void fill_polygon_opaque_plane_limit_inputs(void)
{
    volatile PolygonPlaneFrame frame;
    eax(from_ecx());
    eax(from_eax() << 2);
    asm1 = from_eax();
    eax(from_esi());
    ebx(frame.span_left);
    eax(from_eax() << 2);
    frame.plane_u_step = from_ecx();
    asm2 = from_eax();
    eax(frame.span_right);
    ebx(from_ebx() + 4);
    eax(from_eax() + 1);
    frame.plane_v_step = from_esi();
}

int fill_polygon_opaque_plane_end_is_earlier(void)
{
    return (Coord)from_eax() < (Coord)from_ebx();
}

void fill_polygon_opaque_use_four_plane_limit(void)
{
    eax(from_ebx());
}

void fill_polygon_opaque_plane_row_address(void)
{
    volatile PolygonPlaneFrame frame;
    frame.plane_end = from_eax();
    eax(frame.row);
    ecx(chainplace);
    eax(ylookup[from_eax()]);
    eax(from_eax() + from_ecx());
    frame.row_destination = from_eax();
}

int fill_polygon_opaque_has_plane(void)
{
    volatile PolygonPlaneFrame frame;
    eax(frame.span_left);
    return (Coord)from_eax() < (Coord)frame.plane_end;
}

void fill_polygon_opaque_select_plane(void)
{
    volatile PolygonPlaneFrame frame;
    eax(from_eax() & 3);
    al(pow2char[from_eax()]);
    edx(0x3c5);
    edi(frame.span_left);
    esi(frame.texture_u);
    eax(from_eax() & 255);
    ebx(-1UL);
}

void fill_polygon_draw_opaque_plane(void)
{
    volatile PolygonPlaneFrame frame;
    eax(frame.row_destination);
    edi((Coord)from_edi() >> 2);
    edx(frame.span_left);
    edi(from_edi() + from_eax());
    eax(frame.span_right);
    ecx(globalshade);
    eax(from_eax() - from_edx());
    ecx(from_ecx() << 8);
    eax((Coord)from_eax() >> 2);
    edx(from_ebp());
    hlineasm4(from_eax(), from_ebx(), from_ecx(), from_edx(), from_esi(), from_edi());
}

void fill_polygon_opaque_next_plane(void)
{
    volatile PolygonPlaneFrame frame;
    eax(frame.plane_u_step);
    ebx(frame.texture_u);
    esi(frame.span_left);
    ecx(frame.plane_v_step);
    esi(from_esi() + 1);
    ebx(from_ebx() + from_eax());
}

#pragma aux fill_polygon_opaque_advance_plane_v value [ebp];
Dword fill_polygon_opaque_advance_plane_v(void)
{
    return from_ebp() + from_ecx();
}

void fill_polygon_opaque_store_next_plane(void)
{
    volatile PolygonPlaneFrame frame;
    frame.texture_u = from_ebx();
    frame.span_left = from_esi();
}

void fill_polygon_opaque_restore_steps(void)
{
    volatile PolygonPlaneFrame frame;
    eax(frame.plane_u_step);
    asm1 = from_eax();
    eax(frame.plane_v_step);
}

void fill_polygon_opaque_restore_v_step(void)
{
    asm2 = from_eax();
}

void fill_polygon_opaque_packed_destination(void)
{
    edi(from_ebx());
}

void fill_polygon_draw_opaque_packed(void)
{
    volatile PolygonPlaneFrame frame;
    ebx(frame.span_left);
    esi(frame.texture_u);
    ecx(globalshade);
    eax(*(const volatile Dword *)((const volatile unsigned char *)ylookup + from_eax()));
    edx(from_ebp());
    eax(from_eax() + from_ebx());
    ebx(frameplace);
    ecx(from_ecx() << 8);
    ebx(from_ebx() + from_eax());
    eax(frame.span_length);
    frame.row_destination = from_ebx();
    edi(from_ebx());
    ebx(-1UL);
    hlineasm4(from_eax(), from_ebx(), from_ecx(), from_edx(), from_esi(), from_edi());
    /* Keep the packed call site distinct from the planar call in Watcom. */
    eax(frame.span_length);
}
