/* Clip the floor polygon against the right side of the view frustum. */
typedef unsigned long Word;
typedef struct {
    Word next;
    unsigned char before_clip[0x6c];
    Word output, end, start, fraction;
} ClipPolygonFrame;

extern volatile Word floor_side[], floor_depth[], floor_eye_height[];
extern volatile Word staged_side[], staged_depth[], staged_height[];
extern Word in_eax(Word), in_ebx(Word), in_ecx(Word), in_edx(Word), in_esi(Word), in_edi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern Word from_ebp(void), from_esi(void), from_edi(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern void use_frame(volatile ClipPolygonFrame *);
#pragma aux use_frame = "" parm [ebx] modify exact [];
extern void use_frame_eax(volatile ClipPolygonFrame *);
#pragma aux use_frame_eax = "" parm [eax] modify exact [];
#define AT(array, offset) (*(volatile Word *)((volatile unsigned char *)(array) + (offset)))

#pragma aux first_right_relation value [ecx];
Word first_right_relation(void)
{
    Word x = in_ecx(staged_side[0]);
    Word z = in_esi(staged_depth[0]);
    return x - z;
}

#pragma aux right_clip_is_past_end parm [eax] value [eax];
int right_clip_is_past_end(Word next)
{
    return from_edi() == next;
}

#pragma aux next_right_relation parm [edx] value [ecx];
Word next_right_relation(Word index)
{
    Word x = in_ecx(staged_side[index]);
    return x - staged_depth[index];
}

#pragma aux clip_vertex_is_right_visible parm [eax] value [eax];
int clip_vertex_is_right_visible(Word relation)
{
    return (long)relation <= 0;
}

void stage_right_clip_offsets(void)
{
    volatile ClipPolygonFrame frame;
    use_frame(&frame);
    frame.end = in_edx(from_esi() << 2);
    frame.output = in_edx(from_ebp() << 2);
}

#pragma aux emit_right_visible_vertex parm [eax] [edx];
void emit_right_visible_vertex(Word input, Word output)
{
    volatile ClipPolygonFrame frame;
    Word offset, x, y, z;
    use_frame_eax(&frame);
    frame.end = input;
    frame.output = output;
    offset = in_edx(frame.end);
    output = in_ebx(frame.output);
    x = in_edx(AT(staged_side, offset));
    AT(floor_side, output) = x;
    offset = in_edx(frame.end);
    y = in_edx(AT(staged_height, offset));
    AT(floor_eye_height, output) = y;
    offset = in_edx(frame.end);
    z = in_edx(AT(staged_depth, offset));
    AT(floor_depth, output) = z;
}

#pragma aux prepare_right_x_delta parm [eax] [edx] [ecx] value [eax];
Word prepare_right_x_delta(Word end, Word start, Word fraction)
{
    volatile ClipPolygonFrame frame;
    Word start_x;
    use_frame(&frame);
    frame.next = end;
    frame.start = start;
    frame.fraction = fraction;
    end = in_eax(frame.next);
    start = in_edx(frame.start);
    end = in_eax(end << 2);
    start_x = in_ebx(AT(staged_side, start));
    frame.end = end;
    end = in_eax(AT(staged_side, end));
    end = in_ebx(end - start_x);
    return frame.fraction;
}

#pragma aux emit_right_cross_side parm [eax] [edx];
void emit_right_cross_side(Word displacement, Word start)
{
    volatile ClipPolygonFrame frame;
    Word original, output;
    use_frame(&frame);
    frame.start = start;
    start = in_edx(frame.start);
    original = in_ebx(AT(staged_side, start));
    output = in_edx(from_ebp() << 2);
    displacement = in_eax(displacement + original);
    AT(floor_side, output) = displacement;
}

#define PREPARE_AXIS_DELTA(name, source) \
    Word name(Word end, Word start, Word fraction) \
    { \
        volatile ClipPolygonFrame frame; \
        Word original; \
        use_frame(&frame); \
        frame.end = end; \
        frame.start = start; \
        frame.fraction = fraction; \
        end = in_eax(frame.end); \
        start = in_edx(frame.start); \
        end = in_eax(AT(source, end)); \
        original = in_ebx(AT(source, start)); \
        end = in_ebx(end - original); \
        return frame.fraction; \
    }

#pragma aux prepare_right_y_delta parm [eax] [edx] [ecx] value [eax];
PREPARE_AXIS_DELTA(prepare_right_y_delta, staged_height)

#pragma aux prepare_right_z_delta parm [eax] [edx] [ecx] value [eax];
PREPARE_AXIS_DELTA(prepare_right_z_delta, staged_depth)

#pragma aux emit_right_cross_height parm [eax] [edx] [ecx];
void emit_right_cross_height(Word displacement, Word start, Word output)
{
    volatile ClipPolygonFrame frame;
    Word original;
    use_frame(&frame);
    frame.start = start;
    frame.output = output;
    start = in_edx(frame.start);
    original = in_ebx(AT(staged_height, start));
    output = in_edx(frame.output);
    displacement = in_eax(displacement + original);
    AT(floor_eye_height, output) = displacement;
}

#pragma aux emit_right_cross_depth parm [eax] [edx] [ecx];
void emit_right_cross_depth(Word displacement, Word start, Word output)
{
    volatile ClipPolygonFrame frame;
    Word original;
    use_frame(&frame);
    frame.start = start;
    frame.output = output;
    start = in_edx(frame.start);
    original = in_ebx(AT(staged_depth, start));
    output = in_edx(frame.output);
    displacement = in_eax(displacement + original);
    AT(floor_depth, output) = displacement;
}

#pragma aux advance_right_clip_output value [ebp];
Word advance_right_clip_output(void)
{
    return from_ebp() + 1;
}

#pragma aux enough_right_clip_vertices value [eax];
int enough_right_clip_vertices(void)
{
    return (long)from_ebp() > 2;
}

#pragma aux right_clip_loop value [eax];
int right_clip_loop(void)
{
    return (long)from_esi() < (long)from_edi();
}

#pragma aux clear_right_output value [ebp];
Word clear_right_output(void)
{
    return 0;
}

#pragma aux clear_clip_edge_index value [esi];
Word clear_clip_edge_index(void)
{
    return 0;
}
