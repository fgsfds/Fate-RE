/* Clip linked automap polygons against the top viewport edge. */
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
    Dword clip_flags, output_count, cached_link, output_offset;
    Dword distance_difference, next_offset, bottom, top, left, right;
    Dword accepted_count, first_pair_offset;
    unsigned char between_pair_offsets[0x18];
    Dword second_pair_offset, cut_count, input_count, input_offset;
} ClipPolygonFrame;

extern const volatile Dword window_left, window_top, window_right, window_bottom;
extern volatile Dword rx1[], ry1[], rx2[], ry2[];
extern volatile Dword polygon_successor[], clipped_polygon_successor[];
extern volatile unsigned short p2[];
extern unsigned char ah(unsigned char), from_ah(void);
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];

int clip_top_has_more_cut_pairs(void)
{
    volatile ClipPolygonFrame frame;
    return (long)from_ebx() < (long)frame.cut_count;
}

void clip_top_start_pass(void)
{
    volatile ClipPolygonFrame frame;
    edx(0);
    ebx(0);
    frame.output_count = from_edx();
    frame.accepted_count = from_edx();
    frame.cut_count = from_edx();
}

#pragma aux clip_top_edge value [ebp];
Dword clip_top_edge(void)
{
    volatile ClipPolygonFrame frame;
    return frame.top;
}

#pragma aux clip_top_first_distance value [ebp];
Dword clip_top_first_distance(void)
{
    return from_ebp() - ry2[from_ebx()];
}

void clip_top_visit_vertex(void)
{
    Dword offset = ecx(from_ebx());
    offset = ecx(offset << 2);
    eax(0xfffffffful);
    edi(*(const volatile Dword *)((const volatile char *)clipped_polygon_successor + offset));
    esi(from_ebp());
}

void clip_top_mark_visited(void)
{
    edx(ry2[from_edi()]);
    *(volatile Dword *)((volatile char *)clipped_polygon_successor + from_ecx()) = from_eax();
}

#pragma aux clip_top_next_distance value [ebp];
Dword clip_top_next_distance(void)
{
    return from_ebp() - from_edx();
}

void clip_top_copy_inside_vertex(void)
{
    volatile ClipPolygonFrame frame;
    Dword index = edx(frame.output_count);
    Dword offset = from_ecx();
    rx1[index] = eax(*(const volatile Dword *)((const volatile char *)rx2 + offset));
    ry1[index] = eax(*(const volatile Dword *)((const volatile char *)ry2 + offset));
    eax(index + 1);
    frame.output_count = from_eax();
    polygon_successor[index] = from_eax();
}

void clip_top_intersection_x_inputs(void)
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
    input = ebx(*(const volatile Dword *)((const volatile char *)rx2 + input));
    frame.next_offset = next;
    eax(*(const volatile Dword *)((const volatile char *)rx2 + next));
    ecx(frame.distance_difference);
    eax(from_eax() - input);
    ebx(from_esi());
}

void clip_top_save_intersection_x(void)
{
    volatile ClipPolygonFrame frame;
    Dword offset = edx(frame.input_offset);
    Dword x = ecx(*(const volatile Dword *)((const volatile char *)rx2 + offset));
    offset = edx(frame.output_count);
    offset = edx(offset << 2);
    eax(from_eax() + x);
    frame.output_offset = offset;
    *(volatile Dword *)((volatile char *)rx1 + offset) = from_eax();
}

void clip_top_intersection_y_inputs(void)
{
    volatile ClipPolygonFrame frame;
    Dword next = edx(frame.next_offset);
    Dword offset = eax(frame.input_offset);
    Dword y = edx(*(const volatile Dword *)((const volatile char *)ry2 + next));
    Dword origin = ebx(*(const volatile Dword *)((const volatile char *)ry2 + offset));
    eax(y);
    ecx(frame.distance_difference);
    eax(from_eax() - origin);
    ebx(from_esi());
}

void clip_top_save_intersection_y(void)
{
    volatile ClipPolygonFrame frame;
    Dword offset = edx(frame.input_offset);
    Dword y = ecx(*(const volatile Dword *)((const volatile char *)ry2 + offset));
    offset = edx(frame.output_offset);
    eax(from_eax() + y);
    *(volatile Dword *)((volatile char *)ry1 + offset) = from_eax();
}

void clip_top_record_exit_vertex(void)
{
    volatile ClipPolygonFrame frame;
    Dword cut = eax(frame.cut_count);
    Dword vertex = edx(frame.output_count);
    Dword count = esi(cut + 1);
    p2[cut] = (unsigned short)vertex;
    frame.cut_count = count;
}

void clip_top_append_vertex_link(void)
{
    volatile ClipPolygonFrame frame;
    Dword index = edx(frame.output_count);
    Dword count = eax(index + 1);
    frame.output_count = count;
    polygon_successor[index] = count;
}

int clip_top_has_unvisited_successor(void)
{
    eax(clipped_polygon_successor[from_edi()]);
    ebx(from_edi());
    return (long)from_eax() >= 0;
}

int clip_top_loop_has_enough_vertices(void)
{
    volatile ClipPolygonFrame frame;
    Dword previous = eax(frame.accepted_count);
    Dword count = edx(frame.output_count);
    previous = eax(previous + 3);
    return (long)previous <= (long)count;
}

void clip_top_close_output_loop(void)
{
    volatile ClipPolygonFrame frame;
    Dword end = eax(from_edx());
    Dword begin = edx(frame.accepted_count);
    frame.accepted_count = end;
    polygon_successor[end - 1] = begin;
}

void clip_top_discard_output_loop(void)
{
    volatile ClipPolygonFrame frame;
    frame.output_count = eax(frame.accepted_count);
}

void clip_top_restart_cycle_scan(void)
{
    volatile ClipPolygonFrame frame;
    ebx(1);
    ecx(frame.input_count);
}

int clip_top_scan_found_cycle(void)
{
    return (long)clipped_polygon_successor[from_ebx()] >= 0;
}

int clip_top_scan_in_range(void)
{
    volatile ClipPolygonFrame frame;
    return (long)from_ebx() < (long)frame.input_count;
}

int clip_top_pass_has_enough_vertices(void)
{
    volatile ClipPolygonFrame frame;
    return (long)frame.output_count > 2;
}

void clip_top_store_vertex_link(void)
{
    polygon_successor[from_edx()] = from_eax();
}
