/* Evaluate the floor polygon against the top and bottom frustum planes. */
typedef unsigned long Word;
typedef struct {
    Word next;
} VerticalClipFrame;

extern volatile Word floor_eye_height[], floor_depth[], staged_height[], staged_depth[];
extern const volatile Word half_view_width, view_horizon, view_height;
extern Word in_eax(Word), in_ebx(Word), in_ecx(Word), in_edx(Word), in_esi(Word), in_edi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];

#pragma aux start_top_clip value [ecx];
Word start_top_clip(void)
{
    Word height = in_eax(floor_eye_height[0]);
    Word width = in_ecx(half_view_width);
    Word vertical = in_ecx(width * height);
    Word horizon = in_esi(view_horizon);
    Word depth = in_eax(floor_depth[0]);
    depth = in_eax(depth * horizon);
    in_edi(0);
    vertical = in_ecx(vertical + depth);
    in_esi(0);
    return vertical;
}

#pragma aux next_top_clip parm [edx] value [ecx];
Word next_top_clip(Word index)
{
    Word width = in_ecx(half_view_width);
    Word height = in_ebx(floor_eye_height[index]);
    Word vertical = in_ebx(height * width);
    Word depth = in_edx(floor_depth[index]);
    depth = in_edx(depth * view_horizon);
    return vertical + depth;
}

#pragma aux start_bottom_clip value [ecx];
Word start_bottom_clip(void)
{
    Word horizon = in_eax(view_horizon);
    Word limit = in_eax(horizon - view_height);
    Word depth = in_ecx(staged_depth[0]);
    Word vertical = in_ecx(depth * limit);
    Word width = in_esi(half_view_width);
    Word height = in_eax(staged_height[0]);
    height = in_eax(height * width);
    vertical = in_ecx(vertical + height);
    in_esi(0);
    return vertical;
}

extern void allocate_clip_temp(volatile VerticalClipFrame *);
#pragma aux allocate_clip_temp = "" parm [esi] modify exact [];

void wrap_bottom_clip_index(void)
{
    volatile VerticalClipFrame frame;
    allocate_clip_temp(&frame);
    frame.next = in_ebx(0);
}

#pragma aux stage_bottom_clip parm [ecx] [eax] value [ecx];
Word stage_bottom_clip(Word previous, Word index)
{
    volatile VerticalClipFrame frame;
    Word horizon, window_height, limit, depth, height;
    allocate_clip_temp(&frame);
    frame.next = index;
    horizon = in_ebx(view_horizon);
    in_eax(previous);
    window_height = in_ecx(view_height);
    index = in_edx(frame.next);
    limit = in_ebx(horizon - window_height);
    depth = in_ebx(limit * staged_depth[index]);
    height = in_edx(staged_height[index]);
    height = in_edx(height * half_view_width);
    return height + depth;
}


extern Word horizon_depth_in_ebx(void);
#pragma aux horizon_depth_in_ebx = "" value [ebx] modify exact [];

#pragma aux next_bottom_clip_height parm [edx] value [ecx];
Word next_bottom_clip_height(Word index)
{
    Word height = in_edx(staged_height[index]);
    height = in_edx(height * half_view_width);
    return height + horizon_depth_in_ebx();
}

typedef struct {
    Word next;
    unsigned char before_clip[0x6c];
    Word fraction, start, end, output;
} ClipPolygonFrame;

extern volatile Word floor_side[], staged_side[];
extern Word from_esi(void), from_ebp(void);
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern void use_frame(volatile ClipPolygonFrame *);
#pragma aux use_frame = "" parm [ebx] modify exact [];

#define AT(array, offset) (*(volatile Word *)((volatile unsigned char *)(array) + (offset)))

#pragma aux save_bottom_fraction parm [eax];
void save_bottom_fraction(Word fraction)
{
    volatile ClipPolygonFrame frame;
    use_frame(&frame);
    frame.fraction = fraction;
    frame.start = in_eax(from_esi() << 2);
}

#pragma aux save_bottom_output parm [edx];
void save_bottom_output(Word output)
{
    volatile ClipPolygonFrame frame;
    use_frame(&frame);
    frame.output = output;
}

#pragma aux prepare_bottom_x_delta parm [eax] [edx] [ecx] value [eax];
Word prepare_bottom_x_delta(Word end, Word start, Word fraction)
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

#pragma aux emit_bottom_cross_side parm [eax] [edx];
void emit_bottom_cross_side(Word displacement, Word start)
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

#pragma aux prepare_bottom_y_delta parm [eax] [edx] [ecx] value [eax];
PREPARE_AXIS_DELTA(prepare_bottom_y_delta, staged_height)

#pragma aux prepare_bottom_z_delta parm [eax] [edx] [ecx] value [eax];
PREPARE_AXIS_DELTA(prepare_bottom_z_delta, staged_depth)

#pragma aux emit_bottom_cross_height parm [eax] [edx] [ecx];
void emit_bottom_cross_height(Word displacement, Word start, Word output)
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

#pragma aux emit_bottom_cross_depth parm [eax] [edx] [ecx];
void emit_bottom_cross_depth(Word displacement, Word start, Word output)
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
