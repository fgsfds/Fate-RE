/* Clip the floor polygon against the left side of the view frustum. */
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

#pragma aux quad_input_count value [ebp];
Word quad_input_count(void)
{
    return 4;
}

#pragma aux first_left_relation value [ecx];
Word first_left_relation(void)
{
    Word x = in_ecx(floor_side[0]);
    Word z = in_edx(floor_depth[0]);
    in_edi(0);
    in_esi(0);
    return x + z;
}

#pragma aux set_next_clip_index value [eax];
Word set_next_clip_index(void)
{
    volatile ClipPolygonFrame frame;
    Word next;
    use_frame(&frame);
    next = in_eax(from_esi() + 1);
    frame.next = next;
    return next;
}

#pragma aux next_clip_is_past_end parm [eax] value [eax];
int next_clip_is_past_end(Word next)
{
    return from_ebp() == next;
}

void wrap_next_clip_index(void)
{
    volatile ClipPolygonFrame frame;
    use_frame(&frame);
    frame.next = in_edx(0);
}

#pragma aux stage_clip_relations parm [ecx] [eax] value [eax];
Word stage_clip_relations(Word relation, Word next)
{
    volatile ClipPolygonFrame frame;
    use_frame(&frame);
    frame.next = next;
    in_edx(frame.next);
    return relation;
}

#pragma aux next_left_relation parm [edx] value [ecx];
Word next_left_relation(Word index)
{
    Word x = in_ecx(floor_side[index]);
    return x + floor_depth[index];
}

#pragma aux clip_vertex_is_left_visible parm [eax] value [eax];
int clip_vertex_is_left_visible(Word relation)
{
    return (long)relation >= 0;
}

void stage_left_clip_offsets(void)
{
    volatile ClipPolygonFrame frame;
    use_frame(&frame);
    frame.end = in_edx(from_esi() << 2);
    frame.output = in_edx(from_edi() << 2);
}

extern Word input_in_edi(void);
#pragma aux input_in_edi = "" value [edi] modify exact [];

#pragma aux emit_left_visible_vertex parm [eax] [edx];
void emit_left_visible_vertex(Word input, Word output)
{
    volatile ClipPolygonFrame frame;
    Word offset, x, y, z;
    use_frame_eax(&frame);
    frame.end = input;
    frame.output = output;
    offset = in_edx(frame.end);
    output = in_ebx(frame.output);
    x = in_edx(AT(floor_side, offset));
    AT(staged_side, output) = x;
    offset = in_edx(frame.end);
    y = in_edx(AT(floor_eye_height, offset));
    AT(staged_height, output) = y;
    offset = in_edx(frame.end);
    z = in_edx(AT(floor_depth, offset));
    in_edi(input_in_edi() + 1);
    AT(staged_depth, output) = z;
}

#pragma aux edge_crosses_plane parm [eax] [ecx] value [eax];
int edge_crosses_plane(Word current, Word next)
{
    Word signs = in_edx(current ^ next);
    return (long)signs < 0;
}

extern void stage_cross_ratio(Word, Word, Word);
#pragma aux stage_cross_ratio = "" parm [eax] [edx] [ebx] modify exact [];

#pragma aux prepare_clip_fraction parm [eax] [ecx];
void prepare_clip_fraction(Word current, Word next)
{
    Word delta = in_ebx(current);
    Word high;
    delta = in_ebx(delta - next);
    high = in_edx((long)current >> 2);
    current = in_eax(current << 30);
    stage_cross_ratio(current, high, delta);
}

#pragma aux save_clip_fraction parm [eax];
void save_clip_fraction(Word fraction)
{
    volatile ClipPolygonFrame frame;
    use_frame(&frame);
    frame.fraction = fraction;
    frame.start = in_eax(from_esi() << 2);
}

#pragma aux next_left_clip_edge value [esi];
Word next_left_clip_edge(void)
{
    return from_esi() + 1;
}

#pragma aux finish_left_clip_plane value [eax];
int finish_left_clip_plane(void)
{
    return (long)from_esi() < (long)from_ebp();
}

#pragma aux enough_left_clip_vertices parm [edi] value [eax];
int enough_left_clip_vertices(Word count)
{
    return (long)count > 2;
}


#pragma aux prepare_left_x_delta parm [eax] [edx] [ecx] value [eax];
Word prepare_left_x_delta(Word end, Word start, Word fraction)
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
    start_x = in_ebx(AT(floor_side, start));
    frame.end = end;
    end = in_eax(AT(floor_side, end));
    end = in_ebx(end - start_x);
    return frame.fraction;
}

#pragma aux emit_left_cross_side parm [eax] [edx];
void emit_left_cross_side(Word displacement, Word start)
{
    volatile ClipPolygonFrame frame;
    Word original, output;
    use_frame(&frame);
    frame.start = start;
    start = in_edx(frame.start);
    original = in_ebx(AT(floor_side, start));
    output = in_edx(from_edi() << 2);
    displacement = in_eax(displacement + original);
    AT(staged_side, output) = displacement;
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

#pragma aux prepare_left_y_delta parm [eax] [edx] [ecx] value [eax];
PREPARE_AXIS_DELTA(prepare_left_y_delta, floor_eye_height)

#pragma aux prepare_left_z_delta parm [eax] [edx] [ecx] value [eax];
PREPARE_AXIS_DELTA(prepare_left_z_delta, floor_depth)

#pragma aux save_cross_output parm [edx];
void save_cross_output(Word output)
{
    volatile ClipPolygonFrame frame;
    use_frame(&frame);
    frame.output = output;
}

#pragma aux emit_left_cross_height parm [eax] [edx] [ecx];
void emit_left_cross_height(Word displacement, Word start, Word output)
{
    volatile ClipPolygonFrame frame;
    Word original;
    use_frame(&frame);
    frame.start = start;
    frame.output = output;
    start = in_edx(frame.start);
    original = in_ebx(AT(floor_eye_height, start));
    output = in_edx(frame.output);
    displacement = in_eax(displacement + original);
    AT(staged_height, output) = displacement;
}

#pragma aux emit_left_cross_depth parm [eax] [edx] [ecx];
void emit_left_cross_depth(Word displacement, Word start, Word output)
{
    volatile ClipPolygonFrame frame;
    Word original;
    use_frame(&frame);
    frame.start = start;
    frame.output = output;
    start = in_edx(frame.start);
    original = in_ebx(AT(floor_depth, start));
    output = in_edx(frame.output);
    displacement = in_eax(displacement + original);
    in_edi(from_edi() + 1);
    AT(staged_depth, output) = displacement;
}
