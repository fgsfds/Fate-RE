/* Clip linked automap polygons against the right and bottom viewport edges. */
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
    Dword clip_flags, input_count, cached_link, output_offset;
    Dword distance_difference, next_offset, bottom, top, left, right;
    Dword accepted_count, first_pair_offset;
    unsigned char between_pair_offsets[0x18];
    Dword second_pair_offset, cut_count, output_count, input_offset;
} ClipPolygonFrame;

extern const volatile Dword window_left, window_top, window_right, window_bottom;
extern volatile Dword rx1[], ry1[], rx2[], ry2[];
extern volatile Dword polygon_successor[], clipped_polygon_successor[];
extern volatile unsigned short p2[];
extern unsigned char ah(unsigned char), from_ah(void);
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];

int clip_opposite_edges_required(void)
{
    volatile ClipPolygonFrame frame;
    const volatile unsigned char *flags = (const volatile unsigned char *)&frame.clip_flags;
    return (*flags & 5) != 0;
}

void clip_right_start_pass(void)
{
    volatile ClipPolygonFrame frame;
    esi(0);
    ebx(0);
    frame.output_count = from_esi();
    frame.accepted_count = from_esi();
    frame.cut_count = from_esi();
}

void clip_polygon_right_edge(void)
{
    volatile ClipPolygonFrame frame;
    eax(frame.right);
}

#pragma aux clip_right_first_x value [ebp];
Dword clip_right_first_x(void)
{
    return rx1[from_ebx()];
}

#pragma aux clip_opposite_distance value [ebp];
Dword clip_opposite_distance(void)
{
    return from_ebp() - from_eax();
}

void clip_right_visit_vertex(void)
{
    volatile ClipPolygonFrame frame;
    Dword input = ecx(from_ebx());
    input = ecx(input << 2);
    edx(0xfffffffful);
    edi(*(const volatile Dword *)((const volatile char *)polygon_successor + input));
    eax(frame.right);
    esi(from_ebp());
}

#pragma aux clip_right_next_x value [ebp];
Dword clip_right_next_x(void)
{
    return rx1[from_edi()];
}

void clip_right_mark_visited(void)
{
    *(volatile Dword *)((volatile char *)polygon_successor + from_ecx()) = from_edx();
}

int clip_opposite_vertex_is_outside(void)
{
    return (long)from_esi() >= 0;
}

void clip_right_copy_inside(void)
{
    volatile ClipPolygonFrame frame;
    Dword output = edx(frame.output_count);
    Dword input = from_ecx();
    rx2[output] = eax(*(const volatile Dword *)((const volatile char *)rx1 + input));
    ry2[output] = eax(*(const volatile Dword *)((const volatile char *)ry1 + input));
    eax(output + 1);
    frame.output_count = from_eax();
    clipped_polygon_successor[output] = from_eax();
}

void clip_polygon_bottom_edge(void)
{
    volatile ClipPolygonFrame frame;
    ecx(frame.bottom);
}

#pragma aux clip_bottom_first_y value [ebp];
Dword clip_bottom_first_y(void)
{
    return ry2[from_ebx()];
}

#pragma aux clip_bottom_first_distance value [ebp];
Dword clip_bottom_first_distance(void)
{
    return from_ebp() - from_ecx();
}

void clip_bottom_visit_vertex(void)
{
    volatile ClipPolygonFrame frame;
    Dword input = ecx(from_ebx());
    esi(0xfffffffful);
    input = ecx(input << 2);
    eax(frame.bottom);
    edi(*(const volatile Dword *)((const volatile char *)clipped_polygon_successor + input));
    *(volatile Dword *)((volatile char *)clipped_polygon_successor + input) = from_esi();
    esi(from_ebp());
}

#pragma aux clip_bottom_next_y value [ebp];
Dword clip_bottom_next_y(void)
{
    return ry2[from_edi()];
}
