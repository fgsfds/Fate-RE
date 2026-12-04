/* Clip linked automap polygon loops against the left viewport edge. */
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

int clip_polygon_prepare_window(void)
{
    volatile ClipPolygonFrame frame;
    Dword top, left, right, bottom;
    const volatile unsigned char *flags = (const volatile unsigned char *)&frame.clip_flags;
    frame.left = eax(window_left);
    top = eax(window_top);
    left = edx(frame.left);
    frame.top = top;
    left = edx(left << 16);
    top = ebx(frame.top);
    right = eax(window_right);
    frame.left = left;
    right = eax(right + 1);
    top = ebx(top << 16);
    frame.right = right;
    frame.top = top;
    bottom = eax(window_bottom);
    right = ecx(frame.right);
    bottom = eax(bottom + 1);
    right = ecx(right << 16);
    frame.bottom = bottom;
    bottom = esi(bottom);
    frame.right = right;
    bottom = esi(bottom << 16);
    ah(*flags);
    frame.bottom = bottom;
    return (from_ah() & 10) != 0;
}

void clip_polygon_start_pass(void)
{
    volatile ClipPolygonFrame frame;
    edi(0);
    ebx(0);
    frame.output_count = from_edi();
    frame.accepted_count = from_edi();
    frame.cut_count = from_edi();
}

#pragma aux clip_polygon_left_edge value [ebp];
Dword clip_polygon_left_edge(void)
{
    volatile ClipPolygonFrame frame;
    return frame.left;
}

#pragma aux clip_polygon_first_left_distance value [ebp];
Dword clip_polygon_first_left_distance(void)
{
    return from_ebp() - rx1[from_ebx()];
}

void clip_polygon_visit_vertex(void)
{
    Dword offset = edx(from_ebx());
    ecx(0xfffffffful);
    offset = edx(offset << 2);
    esi(from_ebp());
    edi(*(const volatile Dword *)((const volatile char *)polygon_successor + offset));
}

void clip_polygon_mark_visited(void)
{
    *(volatile Dword *)((volatile char *)polygon_successor + from_edx()) = from_ecx();
}

#pragma aux clip_polygon_next_left_distance value [ebp];
Dword clip_polygon_next_left_distance(void)
{
    return from_ebp() - rx1[from_edi()];
}

int clip_polygon_first_vertex_is_outside(void)
{
    return (long)from_esi() >= 0;
}

void clip_polygon_copy_inside_vertex(void)
{
    volatile ClipPolygonFrame frame;
    Dword index = ecx(frame.output_count);
    Dword offset = from_edx();
    rx2[index] = eax(*(const volatile Dword *)((const volatile char *)rx1 + offset));
    ry2[index] = eax(*(const volatile Dword *)((const volatile char *)ry1 + offset));
    eax(index + 1);
    frame.output_count = from_eax();
    clipped_polygon_successor[index] = from_eax();
}

int clip_polygon_edge_crosses(void)
{
    eax(from_esi());
    eax(from_eax() ^ from_ebp());
    return (long)from_eax() < 0;
}

void clip_polygon_intersection_x_inputs(void)
{
    volatile ClipPolygonFrame frame;
    Dword left = eax(from_esi());
    Dword input, next;
    left = eax(left - from_ebp());
    input = ebx(from_ebx() << 2);
    frame.distance_difference = left;
    next = eax(from_edi());
    frame.input_offset = input;
    next = eax(next << 2);
    input = ebx(*(const volatile Dword *)((const volatile char *)rx1 + input));
    frame.next_offset = next;
    eax(*(const volatile Dword *)((const volatile char *)rx1 + next));
    ecx(frame.distance_difference);
    eax(from_eax() - input);
    ebx(from_esi());
}

void clip_polygon_save_intersection_x(void)
{
    volatile ClipPolygonFrame frame;
    Dword offset = edx(frame.input_offset);
    Dword x = ecx(*(const volatile Dword *)((const volatile char *)rx1 + offset));
    offset = edx(frame.output_count);
    offset = edx(offset << 2);
    eax(from_eax() + x);
    frame.output_offset = offset;
    *(volatile Dword *)((volatile char *)rx2 + offset) = from_eax();
}

void clip_polygon_intersection_y_inputs(void)
{
    volatile ClipPolygonFrame frame;
    Dword next = edx(frame.next_offset);
    Dword offset = eax(frame.input_offset);
    Dword y = edx(*(const volatile Dword *)((const volatile char *)ry1 + next));
    Dword origin = ebx(*(const volatile Dword *)((const volatile char *)ry1 + offset));
    eax(y);
    ecx(frame.distance_difference);
    eax(from_eax() - origin);
    ebx(from_esi());
}

void clip_polygon_save_intersection_y(void)
{
    volatile ClipPolygonFrame frame;
    Dword offset = edx(frame.input_offset);
    Dword y = ecx(*(const volatile Dword *)((const volatile char *)ry1 + offset));
    offset = edx(frame.output_offset);
    eax(from_eax() + y);
    *(volatile Dword *)((volatile char *)ry2 + offset) = from_eax();
}

void clip_polygon_record_exit_vertex(void)
{
    volatile ClipPolygonFrame frame;
    Dword cut = eax(frame.cut_count);
    Dword vertex = edx(frame.output_count);
    Dword count = esi(cut + 1);
    p2[cut] = (unsigned short)vertex;
    frame.cut_count = count;
}

void clip_polygon_append_vertex_link(void)
{
    volatile ClipPolygonFrame frame;
    Dword index = edx(frame.output_count);
    Dword count = eax(index + 1);
    frame.output_count = count;
    clipped_polygon_successor[index] = count;
}

int clip_polygon_has_unvisited_successor(void)
{
    eax(polygon_successor[from_edi()]);
    ebx(from_edi());
    return (long)from_eax() >= 0;
}

int clip_polygon_loop_has_enough_vertices(void)
{
    volatile ClipPolygonFrame frame;
    Dword previous = eax(frame.accepted_count);
    Dword count = edx(frame.output_count);
    previous = eax(previous + 3);
    return (long)previous <= (long)count;
}

void clip_polygon_close_output_loop(void)
{
    volatile ClipPolygonFrame frame;
    Dword end = eax(from_edx());
    Dword begin = edx(frame.accepted_count);
    frame.accepted_count = end;
    clipped_polygon_successor[end - 1] = begin;
}

void clip_polygon_discard_output_loop(void)
{
    volatile ClipPolygonFrame frame;
    frame.output_count = eax(frame.accepted_count);
}

void clip_polygon_restart_cycle_scan(void)
{
    volatile ClipPolygonFrame frame;
    ebx(1);
    ecx(frame.input_count);
}

int clip_polygon_scan_is_done(void)
{
    return (long)from_ebx() >= (long)from_ecx();
}

int clip_polygon_scan_found_cycle(void)
{
    return (long)polygon_successor[from_ebx()] >= 0;
}

void clip_polygon_advance_cycle_scan(void)
{
    ebx(from_ebx() + 1);
}

int clip_polygon_scan_in_range(void)
{
    volatile ClipPolygonFrame frame;
    return (long)from_ebx() < (long)frame.input_count;
}

int clip_polygon_pass_has_enough_vertices(void)
{
    volatile ClipPolygonFrame frame;
    return (long)frame.output_count > 2;
}

void clip_polygon_reject(void)
{
    esi(0);
}

void clip_polygon_start_pair_walk(void)
{
    ebx(1);
}
