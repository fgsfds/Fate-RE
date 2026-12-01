/* Set up scanline buckets and store polygon edge samples. */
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
    unsigned char before_vertex[16];
    Dword vertex_index, unused_20, row;
    unsigned char before_samples[8];
    Dword samples;
    unsigned char before_edge_x[20];
    Dword descending_x, ascending_x;
    unsigned char after_edge_x[8];
} PolygonFillFrame;

extern const volatile Dword presentation_height, rx1[], ry1[], polygon_successor[];
extern volatile short polygon_edge_samples[];
extern volatile Dword polygon_ascending_cursor[], polygon_descending_cursor[];
extern short from_si(void), from_di(void);
#pragma aux from_si = "" value [si] modify exact [];
#pragma aux from_di = "" value [di] modify exact [];

void fill_polygon_start_y_bounds(void)
{
    volatile PolygonFillFrame frame;
    ebx(from_eax());
    edx(0x7ffffffful);
    ecx(0x80000000ul);
    eax(from_eax() - 1);
    frame.minimum_y = from_edx();
    frame.maximum_y = from_ecx();
    frame.vertex_index = from_eax();
}

int fill_polygon_minimum_precedes_vertex(void)
{
    volatile PolygonFillFrame frame;
    frame.row = eax(ry1[from_esi()]);
    eax(frame.minimum_y);
    edi(frame.row);
    return (long)from_eax() < (long)from_edi();
}

void fill_polygon_minimum_from_vertex(void)
{
    eax(from_edi());
}

#pragma aux fill_polygon_read_row value [ebp];
Dword fill_polygon_read_row(void)
{
    volatile PolygonFillFrame frame;
    return frame.row;
}

int fill_polygon_maximum_follows_vertex(void)
{
    volatile PolygonFillFrame frame;
    frame.minimum_y = from_eax();
    eax(frame.maximum_y);
    return (long)from_eax() > (long)from_ebp();
}

void fill_polygon_maximum_from_vertex(void)
{
    eax(from_ebp());
}

void fill_polygon_record_maximum(void)
{
    volatile PolygonFillFrame frame;
    frame.maximum_y = from_eax();
    --frame.vertex_index;
}

int fill_polygon_has_y_bound_vertex(void)
{
    volatile PolygonFillFrame frame;
    return (long)esi(frame.vertex_index) >= 0;
}

void fill_polygon_minimum_integer(void)
{
    volatile PolygonFillFrame frame;
    edi(frame.minimum_y);
}

#pragma aux fill_polygon_read_maximum_y value [ebp];
Dword fill_polygon_read_maximum_y(void)
{
    volatile PolygonFillFrame frame;
    return frame.maximum_y;
}

void fill_polygon_round_minimum(void)
{
    edi((long)from_edi() >> 16);
}

#pragma aux fill_polygon_round_maximum value [ebp];
Dword fill_polygon_round_maximum(void)
{
    return (long)from_ebp() >> 16;
}

int fill_polygon_save_integer_y_bounds(void)
{
    volatile PolygonFillFrame frame;
    frame.minimum_y = from_edi();
    frame.maximum_y = from_ebp();
    return (long)from_edi() >= 0;
}

void fill_polygon_clip_minimum_y(void)
{
    volatile PolygonFillFrame frame;
    edx(0);
    frame.minimum_y = from_edx();
}

int fill_polygon_maximum_below_viewport(void)
{
    volatile PolygonFillFrame frame;
    Dword row = eax(frame.maximum_y);
    Dword height = ecx(presentation_height);
    return (long)row < (long)height;
}

void fill_polygon_clip_maximum_y(void)
{
    volatile PolygonFillFrame frame;
    frame.maximum_y = eax(from_ecx() - 1);
}

void fill_polygon_start_row_samples(void)
{
    volatile PolygonFillFrame frame;
    esi((Dword)polygon_edge_samples);
    eax(frame.minimum_y);
    edx(frame.maximum_y);
    frame.samples = from_esi();
    frame.row = from_eax();
}

enum {
    SAMPLE_SIDE_BYTES = 21 * sizeof(short),
    SAMPLE_ROW_BYTES = 2 * SAMPLE_SIDE_BYTES
};

void fill_polygon_assign_row_samples(void)
{
    volatile PolygonFillFrame frame;
    Dword row = from_eax();
    Dword samples = ecx(frame.samples);
    polygon_descending_cursor[row] = samples;
    samples = ecx(samples + SAMPLE_SIDE_BYTES);
    polygon_ascending_cursor[row] = samples;
    samples = ecx(frame.samples);
    esi(row + 1);
    samples = ecx(samples + SAMPLE_ROW_BYTES);
    frame.row = from_esi();
    frame.samples = samples;
}

int fill_polygon_has_sample_row(void)
{
    volatile PolygonFillFrame frame;
    return (long)eax(frame.row) <= (long)from_edx();
}

void fill_polygon_start_edge_walk(void)
{
    volatile PolygonFillFrame frame;
    frame.vertex_index = ebx(from_ebx() - 1);
}

void fill_polygon_find_edge_y_values(void)
{
    Dword start = ebx(from_edi());
    Dword finish;
    start = ebx(start << 2);
    finish = eax(*(const volatile Dword *)((const volatile char *)polygon_successor + start));
    finish = eax(finish << 2);
    ecx(*(const volatile Dword *)((const volatile char *)ry1 + start));
}

#pragma aux fill_polygon_successor_y value [ebp];
Dword fill_polygon_successor_y(void)
{
    return *(const volatile Dword *)((const volatile char *)ry1 + from_eax());
}

int fill_polygon_edge_is_row_flat(void)
{
    volatile PolygonFillFrame frame;
    esi(from_ecx());
    edi(from_ebp());
    esi((long)from_esi() >> 16);
    edi((long)from_edi() >> 16);
    frame.edge_begin_y = from_ecx();
    return from_esi() == from_edi();
}

void fill_polygon_edge_slope_inputs(void)
{
    volatile PolygonFillFrame frame;
    Dword x0 = ebx(*(const volatile Dword *)((const volatile char *)rx1 + from_ebx()));
    Dword x1 = eax(*(const volatile Dword *)((const volatile char *)rx1 + from_eax()));
    frame.ascending_x = x0;
    frame.descending_x = x1;
    ebx(from_ebp());
    edx(frame.ascending_x);
    ebx(from_ebx() - from_ecx());
    eax(from_eax() - from_edx());
    edx(from_eax());
    edx((long)from_edx() >> 16);
    eax(from_eax() << 16);
}

int fill_polygon_edge_is_descending(void)
{
    ecx(from_eax());
    return (long)from_edi() <= (long)from_esi();
}

void fill_polygon_start_ascending_samples(void)
{
    volatile PolygonFillFrame frame;
    Dword x = edx(frame.ascending_x);
    x = edx(x + from_eax());
    frame.row = from_esi();
    frame.ascending_x = x;
}

void fill_polygon_ascending_row_sample(void)
{
    volatile PolygonFillFrame frame;
    Dword x = eax(frame.ascending_x);
    x = eax((long)x >> 16);
    esi(x);
    eax(frame.row);
    ebx(polygon_ascending_cursor[from_eax()]);
}

#pragma aux fill_polygon_next_sample_pointer value [ebp];
Dword fill_polygon_next_sample_pointer(void)
{
    return from_ebx() + 2;
}

void fill_polygon_save_ascending_sample(void)
{
    volatile PolygonFillFrame frame;
    Dword x = edx(frame.ascending_x);
    polygon_ascending_cursor[from_eax()] = from_ebp();
    x = edx(x + from_ecx());
    *(volatile short *)from_ebx() = from_si();
    ebx(from_eax() + 1);
    frame.ascending_x = x;
    frame.row = from_ebx();
}

int fill_polygon_has_ascending_sample(void)
{
    volatile PolygonFillFrame frame;
    return (long)from_edi() > (long)frame.row;
}

void fill_polygon_start_descending_samples(void)
{
    volatile PolygonFillFrame frame;
    Dword x = ebx(frame.descending_x);
    x = ebx(x + from_eax());
    frame.row = from_edi();
    frame.descending_x = x;
}

void fill_polygon_descending_row_sample(void)
{
    volatile PolygonFillFrame frame;
    Dword x = eax(frame.descending_x);
    edi(eax((long)x >> 16));
    eax(from_ebx());
    ebx(polygon_descending_cursor[from_ebx()]);
}

void fill_polygon_store_descending_pointer(void)
{
    polygon_descending_cursor[from_eax()] = from_ebp();
}

#pragma aux fill_polygon_keep_current_descending_row value [ebp];
Dword fill_polygon_keep_current_descending_row(void)
{
    return from_eax();
}

void fill_polygon_save_descending_sample(void)
{
    volatile PolygonFillFrame frame;
    *(volatile short *)from_ebx() = from_di();
    edi(frame.descending_x);
}

#pragma aux fill_polygon_increment_descending_row value [ebp];
Dword fill_polygon_increment_descending_row(void)
{
    return from_ebp() + 1;
}

void fill_polygon_advance_descending_sample(void)
{
    volatile PolygonFillFrame frame;
    Dword x = edi(from_edi() + from_ecx());
    frame.row = from_ebp();
    frame.descending_x = x;
}

int fill_polygon_has_descending_sample(void)
{
    volatile PolygonFillFrame frame;
    return (long)from_esi() > (long)ebx(frame.row);
}

int fill_polygon_has_edge(void)
{
    volatile PolygonFillFrame frame;
    return (long)edi(frame.vertex_index) >= 0;
}

#pragma aux fill_polygon_largest_signed_y value [edx];
Dword fill_polygon_largest_signed_y(void)
{
    return 0x7ffffffful;
}

void fill_polygon_ascending_fraction_base(void)
{
    ebx(from_esi());
    ebx(from_ebx() << 16);
}

void fill_polygon_descending_fraction_base(void)
{
    ebx(from_edi());
    ebx(from_ebx() << 16);
}

#pragma aux fill_polygon_read_edge_begin value [ebp];
Dword fill_polygon_read_edge_begin(void)
{
    volatile PolygonFillFrame frame;
    return frame.edge_begin_y;
}

void fill_polygon_fraction_remainder(void)
{
    ebx(from_ebx() + 65535ul);
    ebx(from_ebx() - from_ebp());
}

#pragma aux fill_polygon_keep_fraction value [ebp];
Dword fill_polygon_keep_fraction(void)
{
    return from_ebx();
}

void fill_polygon_fraction_product_inputs(void)
{
    ebx(from_eax());
    eax(from_ebp());
}
