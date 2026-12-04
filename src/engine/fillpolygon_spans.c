/* Set up polygon scanline spans and select edge sample pairs. */
typedef unsigned long Dword;
extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_esi(void), from_edi(void), from_ebp(void);
extern short ax(short), from_ax(void), from_dx(void);
extern unsigned char al(unsigned char), dl(unsigned char), from_al(void);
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
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];

typedef struct {
    Dword minimum_y, edge_begin_y, maximum_y;
    unsigned char before_span_length[12];
    Dword span_length, sample_index, unused_20, row;
    Dword centered_row, centered_x, samples, ascending_samples;
    unsigned char before_span_bounds[16];
    Dword span_right, span_left, texture_u, unused_54;
} PolygonSpanFrame;

extern volatile short polygon_edge_samples[];
extern volatile Dword polygon_descending_cursor[];
extern const volatile Dword presentation_height, presentation_width, viewingrange_reciprocal;
extern volatile Dword globalx1, globaly2, globalposx, globalposy;
extern const volatile Dword asm1, asm2;
extern const volatile unsigned char chainstat, automap_texture_flags;
extern unsigned char ah(unsigned char), bl(unsigned char), from_ah(void);
extern short ax(short), bx(short), cx(short), from_ax(void), from_bx(void), from_cx(void);
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux bx = "" parm [bx] value [bx] modify exact [];
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_bx = "" value [bx] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
extern void setuphlineasm4(Dword, Dword);
#pragma aux setuphlineasm4 parm [eax] [ebx] modify exact [eax ebx ecx edx esi edi];

void fill_polygon_x_scale_inputs(void)
{
    ebx(viewingrange_reciprocal);
    eax(globalx1);
}

void fill_polygon_y_scale_inputs(void)
{
    volatile PolygonSpanFrame frame;
    ebx(viewingrange_reciprocal);
    globalx1 = from_eax();
    eax(globaly2);
    ecx(frame.minimum_y);
}

void fill_polygon_center_y(void)
{
    Dword height = ebx(presentation_height);
    ecx(from_ecx() + 1);
    height = ebx((long)height >> 1);
    ecx(from_ecx() - height);
    globaly2 = from_eax();
    eax(from_eax() * from_ecx());
}

#pragma aux fill_polygon_read_scaled_u_step value [ebp];
Dword fill_polygon_read_scaled_u_step(void)
{
    return globalx1;
}

int fill_polygon_row_uses_planar_output(void)
{
    volatile PolygonSpanFrame frame;
    ebx(from_ecx());
    ebx(from_ebx() * from_ebp());
    edx(globalposx);
    frame.centered_row = from_ecx();
    ecx(globalposy);
    edx(from_edx() + from_ebx());
    ecx(from_ecx() + from_eax());
    ah(chainstat);
    globalposx = from_edx();
    globalposy = from_ecx();
    return from_ah() != 0;
}

void fill_polygon_scaled_row_steps(void)
{
    ebx(asm2);
    eax(asm1);
    ebx(from_ebx() << 2);
    eax(from_eax() << 2);
}

void fill_polygon_linear_row_steps(void)
{
    ebx(asm2);
    eax(asm1);
}

void fill_polygon_initialize_row_walk(void)
{
    volatile PolygonSpanFrame frame;
    setuphlineasm4(from_eax(), from_ebx());
    esi((Dword)polygon_edge_samples);
    eax(frame.minimum_y);
    frame.samples = from_esi();
    frame.row = from_eax();
}

void fill_polygon_read_row_sample_count(void)
{
    volatile PolygonSpanFrame frame;
    Dword first = edi(frame.samples);
    Dword end = eax(polygon_descending_cursor[from_eax()]);
    end = eax(end - first);
    end = eax((long)end >> 1);
    first = ebx(first + 21 * sizeof(short));
    end = eax(end - 1);
    frame.ascending_samples = first;
    frame.sample_index = end;
}

void fill_polygon_begin_row_pair_selection(void)
{
    eax(from_ebp());
    esi(0);
    edi(0);
}

void fill_polygon_read_descending_base(void)
{
    volatile PolygonSpanFrame frame;
    edx(frame.samples);
}

#pragma aux fill_polygon_descending_sample_offset value [ebp];
Dword fill_polygon_descending_sample_offset(void)
{
    return from_eax() + from_eax();
}

#pragma aux fill_polygon_descending_sample_address value [ebp];
Dword fill_polygon_descending_sample_address(void)
{
    return from_ebp() + from_edx();
}

int fill_polygon_descending_sample_is_later(void)
{
    cx(*(const volatile short *)from_ebp());
    return from_cx() >= *(const volatile short *)from_ebx();
}

void fill_polygon_select_descending_candidate(void)
{
    esi(from_eax());
}

void fill_polygon_read_ascending_base(void)
{
    volatile PolygonSpanFrame frame;
    ebx(frame.ascending_samples);
    ecx(from_eax() + from_eax());
}

#pragma aux fill_polygon_ascending_base value [ebp];
Dword fill_polygon_ascending_base(void)
{
    volatile PolygonSpanFrame frame;
    return frame.ascending_samples;
}

int fill_polygon_ascending_sample_is_later(void)
{
    ecx(from_ecx() + from_ebx());
    ebx(from_edi() + from_edi());
    ebx(from_ebx() + from_ebp());
    cx(*(const volatile short *)from_ecx());
    return from_cx() >= *(const volatile short *)from_ebx();
}

void fill_polygon_select_ascending_candidate(void)
{
    edi(from_eax());
}

void fill_polygon_previous_sample_index(void)
{
    eax(from_eax() - 1);
}

#pragma aux fill_polygon_descending_base value [ebp];
Dword fill_polygon_descending_base(void)
{
    volatile PolygonSpanFrame frame;
    return frame.samples;
}

int fill_polygon_find_more_samples(void)
{
    ebx(from_esi() + from_esi());
    ebx(from_ebx() + from_ebp());
    return (long)from_eax() > 0;
}

void fill_polygon_consume_descending_sample(void)
{
    volatile PolygonSpanFrame frame;
    frame.span_left = eax(*(const volatile short *)from_ebx());
    ecx(frame.sample_index);
}

void fill_polygon_store_descending_sample_tail(void)
{
    volatile PolygonSpanFrame frame;
    const volatile short *base = (const volatile short *)eax(from_ebp());
    ax(base[from_ecx()]);
    edx(frame.ascending_samples);
    *(volatile short *)from_ebx() = from_ax();
}

void fill_polygon_consume_ascending_sample(void)
{
    volatile PolygonSpanFrame frame;
    Dword dest = eax(from_edi() + from_edi());
    dest = eax(dest + from_edx());
    ebx(*(const volatile short *)dest);
    ebx(from_ebx() - 1);
    frame.span_right = from_ebx();
    ebx(from_edx());
    bx(((const volatile short *)from_ebx())[from_ecx()]);
    *(volatile short *)dest = from_bx();
}

int fill_polygon_span_is_empty(void)
{
    volatile PolygonSpanFrame frame;
    return (long)eax(frame.span_left) > (long)frame.span_right;
}

void fill_polygon_span_u_step_input(void)
{
    volatile PolygonSpanFrame frame;
    Dword width = ebx(presentation_width);
    eax(from_eax() + 1);
    width = ebx((long)width >> 1);
    eax(from_eax() - width);
    ecx(asm1);
    frame.centered_x = from_eax();
    eax(from_eax() * from_ecx());
    esi(asm2);
}

#pragma aux fill_polygon_span_x_offset value [ebp];
Dword fill_polygon_span_x_offset(void)
{
    volatile PolygonSpanFrame frame;
    return frame.centered_x;
}

#pragma aux fill_polygon_span_v_product value [ebp];
Dword fill_polygon_span_v_product(void)
{
    return from_ebp() * from_esi();
}

void fill_polygon_span_color_inputs(void)
{
    volatile PolygonSpanFrame frame;
    Dword left = edx(frame.span_left);
    Dword u = ebx(globalposx);
    edi(globalposy);
    u = ebx(u + from_eax());
    eax(frame.span_right);
    frame.texture_u = u;
}

#pragma aux fill_polygon_span_v_origin value [ebp];
Dword fill_polygon_span_v_origin(void)
{
    return from_ebp() - from_edi();
}

int fill_polygon_span_is_masked(void)
{
    volatile PolygonSpanFrame frame;
    eax(from_eax() - from_edx());
    ebx(0);
    frame.span_length = from_eax();
    eax(frame.row);
    bl(automap_texture_flags);
    eax(from_eax() << 2);
    return (long)from_ebx() >= 1;
}
