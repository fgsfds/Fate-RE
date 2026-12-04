/* Stage the lower row bounds while walking the opposite polygon edges. */
typedef unsigned long Word;
typedef struct {
    Word next, start_y, end_x, max_x, last_index, min_x, first_index;
} FloorEdgeFrame;

extern volatile Word floor_screen_x[], floor_screen_y[];
extern volatile short lower_wall[];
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
#define AT(array, offset) (*(volatile Word *)((volatile unsigned char *)array + (offset)))

void wrap_lower_index(void)
{
    volatile FloorEdgeFrame frame;
    use_frame(&frame);
    frame.next = in_edi(0);
}

extern void lower_edge_offsets(Word, Word);
#pragma aux lower_edge_offsets = "" parm [ecx] [esi] modify exact [];

#pragma aux get_lower_edge_offsets parm [eax];
void get_lower_edge_offsets(Word next)
{
    volatile FloorEdgeFrame frame;
    Word offset;
    use_frame(&frame);
    frame.next = next;
    next = in_ecx(frame.next);
    offset = in_esi(from_esi() << 2);
    next = in_ecx(next << 2);
    lower_edge_offsets(next, offset);
}

#pragma aux lower_edge_has_columns parm [ecx] value [eax];
int lower_edge_has_columns(Word next)
{
    volatile FloorEdgeFrame frame;
    Word end, start;
    use_frame(&frame);
    end = in_eax(AT(floor_screen_x, from_esi()));
    start = in_edi(AT(floor_screen_x, next));
    end = in_eax(end + 0xffffUL);
    start = in_edi(start + 0xffffUL);
    end = in_eax((long)end >> 16);
    start = in_edi((long)start >> 16);
    frame.end_x = end;
    return (long)start < (long)end;
}

extern void hold_lower_slope(Word, Word, Word);
#pragma aux hold_lower_slope = "" parm [eax] [edx] [ebx] modify exact [];

#pragma aux prepare_lower_slope parm [ecx];
void prepare_lower_slope(Word next)
{
    Word x = in_ebx(AT(floor_screen_x, next));
    Word end = in_edx(AT(floor_screen_x, from_esi()));
    Word y = in_eax(AT(floor_screen_y, next));
    Word high;
    x = in_ebx(x - end);
    y = in_eax(y - AT(floor_screen_y, from_esi()));
    high = in_edx((long)y >> 16);
    y = in_eax(y << 16);
    hold_lower_slope(y, high, x);
}

extern void hold_lower_sample(Word, Word);
#pragma aux hold_lower_sample = "" parm [eax] [ebx] modify exact [];

#pragma aux prepare_lower_sample parm [eax] [ecx];
void prepare_lower_sample(Word slope, Word next)
{
    Word column, start;
    slope = in_esi(slope);
    column = in_eax(from_edi());
    start = in_ebx(AT(floor_screen_x, next));
    column = in_eax(column << 16);
    column = in_eax(column - start);
    hold_lower_sample(column, slope);
}

extern void lower_row_loop_ready(Word, Word, Word);
#pragma aux lower_row_loop_ready = "" parm [eax] [ecx] [edx] modify exact [];

#pragma aux begin_lower_row_loop parm [eax] [ecx] [edx];
void begin_lower_row_loop(Word delta, Word next, Word end)
{
    volatile FloorEdgeFrame frame;
    Word y, run, destination;
    use_frame(&frame);
    frame.end_x = end;
    y = in_edx(AT(floor_screen_y, next));
    run = in_ecx(frame.end_x);
    y = in_edx(y + delta);
    run = in_ecx(run - from_edi());
    destination = in_eax(from_edi() * 2UL);
    destination = in_eax(destination + (Word)lower_wall);
    frame.start_y = y;
    lower_row_loop_ready(destination, run, y);
}

#pragma aux last_lower_vertex parm [eax];
int last_lower_vertex(Word first)
{
    volatile FloorEdgeFrame frame;
    use_frame(&frame);
    frame.first_index = first;
    return from_esi() == frame.first_index;
}


#pragma aux subtract_lower_start_y parm [eax] value [eax];
Word subtract_lower_start_y(Word next_y)
{
    return next_y - AT(floor_screen_y, from_esi());
}
