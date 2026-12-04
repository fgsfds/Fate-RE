/* Walk projected polygon edges and publish the upper row bounds. */
typedef unsigned long Word;
typedef struct {
    Word next, start_y, end_x, max_x, last_index, min_x, first_index;
} FloorEdgeFrame;

extern volatile Word floor_screen_x[], floor_screen_y[];
extern volatile short upper_wall[];
extern Word in_eax(Word), in_ebx(Word), in_ecx(Word), in_edx(Word), in_esi(Word), in_edi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern Word from_esi(void), from_edi(void);
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern void use_frame(volatile FloorEdgeFrame *);
#pragma aux use_frame = "" parm [ebx] modify exact [];
#define AT(array, offset) (*(volatile Word *)((volatile unsigned char *)(array) + (offset)))

#pragma aux first_upper_vertex parm [eax] value [esi];
Word first_upper_vertex(Word first)
{
    volatile FloorEdgeFrame frame;
    use_frame(&frame);
    frame.first_index = first;
    return frame.first_index;
}

extern void retain_columns(Word, Word);
#pragma aux retain_columns = "" parm [eax] [esi] modify exact [];

#pragma aux scale_upper_indices parm [eax];
void scale_upper_indices(Word next)
{
    volatile FloorEdgeFrame frame;
    Word start;
    use_frame(&frame);
    frame.next = next;
    next = in_eax(frame.next);
    next = in_eax(next << 2);
    start = in_esi(from_esi() << 2);
    retain_columns(next, start);
}

#pragma aux upper_edge_has_columns parm [eax];
int upper_edge_has_columns(Word end)
{
    volatile FloorEdgeFrame frame;
    Word last, first;
    use_frame(&frame);
    last = in_edx(AT(floor_screen_x, end));
    first = in_edi(AT(floor_screen_x, from_esi()));
    last = in_edx(last + 0xffffUL);
    first = in_edi(first + 0xffffUL);
    last = in_edx((long)last >> 16);
    first = in_edi((long)first >> 16);
    frame.end_x = last;
    return (long)first < (long)last;
}

extern void hold_edge_delta(Word, Word, Word);
#pragma aux hold_edge_delta = "" parm [eax] [edx] [ebx] modify exact [];

#pragma aux prepare_upper_edge_slope parm [eax];
void prepare_upper_edge_slope(Word end)
{
    Word dx = in_edx(AT(floor_screen_x, end));
    Word x = in_ebx(AT(floor_screen_x, from_esi()));
    Word y = in_ecx(AT(floor_screen_y, from_esi()));
    Word dy, high;
    dx = in_edx(dx - x);
    dy = in_eax(AT(floor_screen_y, end));
    dx = in_ebx(dx);
    dy = in_eax(dy - y);
    high = in_edx((long)dy >> 16);
    dy = in_eax(dy << 16);
    hold_edge_delta(dy, high, dx);
}

extern void hold_upper_sample(Word, Word);
#pragma aux hold_upper_sample = "" parm [eax] [ebx] modify exact [];

#pragma aux prepare_upper_sample parm [eax];
void prepare_upper_sample(Word slope)
{
    Word column, original;
    slope = in_ecx(slope);
    column = in_eax(from_edi());
    original = in_edx(AT(floor_screen_x, from_esi()));
    column = in_eax(column << 16);
    slope = in_ebx(slope);
    hold_upper_sample(column - original, slope);
}

extern Word slope_in_ecx(void);
#pragma aux slope_in_ecx = "" value [ecx] modify exact [];
extern void hold_upper_loop(short *, Word, Word, Word);
#pragma aux hold_upper_loop = "" parm [eax] [ecx] [edx] [esi] modify exact [];

#pragma aux begin_upper_row_loop parm [eax] [ecx];
void begin_upper_row_loop(Word delta, Word end)
{
    volatile FloorEdgeFrame frame;
    Word value, run, destination;
    use_frame(&frame);
    frame.end_x = end;
    value = in_edx(AT(floor_screen_y, from_esi()));
    value = in_edx(value + delta);
    run = in_eax(frame.end_x);
    run = in_eax(run - from_edi());
    destination = in_ebx(from_edi() * 2UL);
    in_esi(slope_in_ecx());
    destination = in_ebx(destination + (Word)upper_wall);
    run = in_ecx(run);
    destination = in_eax(destination);
    frame.start_y = value;
    hold_upper_loop((short *)destination, run, value, from_esi());
}

extern void retain_row_pair(short *, Word, Word);
#pragma aux retain_row_pair = "" parm [eax] [edx] [ecx] modify exact [];

#pragma aux fill_upper_row_pair parm [eax] [edx] [ecx];
void fill_upper_row_pair(volatile Word *destination, Word y, Word count)
{
    Word a = in_ebx(y);
    y = in_edx(y + from_esi());
    a = in_ebx((long)a >> 16);
    {
        Word b = in_edi(y);
        b = in_edi(b & 0xffff0000UL);
        y = in_edx(y + from_esi());
        a = in_ebx(a + b);
    }
    *destination = a;
    retain_row_pair((short *)(destination + 1), y, count - 2);
}


#pragma aux store_odd_upper_row parm [eax] [edx] [ecx];
void store_odd_upper_row(volatile short *destination, Word y, Word count)
{
    Word row = in_ebx((long)in_ebx(y) >> 16);
    *destination = (short)row;
    in_edx(y + from_esi());
    in_eax((Word)(destination + 1));
    in_ecx(count - 1);
}

#pragma aux store_last_upper_row parm [eax] [edx];
void store_last_upper_row(volatile short *destination, Word y)
{
    Word row = in_ebx((long)in_ebx(y) >> 16);
    *destination = (short)row;
}

#pragma aux reserve_upper_row_pair parm [ecx] value [ecx];
Word reserve_upper_row_pair(Word count)
{
    return count - 2UL;
}

#pragma aux advance_upper_pair_pointer parm [eax] value [eax];
Word advance_upper_pair_pointer(Word destination)
{
    return destination + 4UL;
}

extern unsigned char upper_pointer_in_al(void), upper_count_in_cl(void);
#pragma aux upper_pointer_in_al = "" value [al] modify exact [];
#pragma aux upper_count_in_cl = "" value [cl] modify exact [];

int upper_needs_alignment(void)
{
    return (upper_pointer_in_al() & 2) != 0;
}

int upper_has_odd_tail(void)
{
    return (upper_count_in_cl() & 1) != 0;
}

#pragma aux upper_has_samples parm [ecx] value [eax];
int upper_has_samples(Word count)
{
    return count != 0;
}

#pragma aux save_upper_slope parm [ecx] value [ebx];
Word save_upper_slope(Word slope)
{
    return slope;
}

#pragma aux next_upper_vertex parm [eax] value [esi];
Word next_upper_vertex(Word next)
{
    volatile FloorEdgeFrame frame;
    use_frame(&frame);
    frame.next = next;
    return frame.next;
}

#pragma aux last_upper_vertex parm [eax];
int last_upper_vertex(Word last)
{
    volatile FloorEdgeFrame frame;
    use_frame(&frame);
    frame.last_index = last;
    return from_esi() == frame.last_index;
}
