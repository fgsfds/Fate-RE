/* Project clipped floor-sprite vertices and track the left and right extremes. */
typedef unsigned long Word;
typedef struct {
    unsigned char pad0[0xc];
    long right, right_index, left, left_index;
} FloorProjectionFrame;

extern volatile Word floor_side[], floor_depth[], floor_eye_height[];
extern volatile long floor_screen_x[], floor_screen_y[];
extern const volatile Word viewport_width, view_height, view_horizon;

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
extern void use_frame(volatile FloorProjectionFrame *);
#pragma aux use_frame = "" parm [ebx] modify exact [];
#define AT(type, array, offset) (*(volatile type *)((volatile unsigned char *)(array) + (offset)))

void initialize_floor_screen_extrema(void)
{
    volatile FloorProjectionFrame frame;
    long unset, smallest, largest;
    use_frame(&frame);
    unset = in_ecx(0xffffffffUL);
    smallest = in_esi(0x7fffffffUL);
    largest = in_eax(0x80000000UL);
    frame.left_index = unset;
    frame.left = smallest;
    frame.right_index = unset;
    frame.right = largest;
    in_esi(0);
}

extern void projection_inputs(Word, Word, Word);
#pragma aux projection_inputs = "" parm [eax] [ebx] [ecx] modify exact [];

void stage_floor_x_projection(void)
{
    Word offset = in_edi(from_esi());
    Word scale = in_ebx(viewport_width);
    Word x, z;
    offset = in_edi(offset << 2);
    scale = in_ebx(scale << 15);
    z = in_ecx(AT(Word, floor_depth, offset));
    x = in_eax(AT(Word, floor_side, offset));
    projection_inputs(x, scale, z);
}

#pragma aux stage_floor_y_projection parm [eax];
void stage_floor_y_projection(Word projected_x)
{
    Word scale = in_ebx(viewport_width);
    Word z;
    scale = in_ebx(scale << 15);
    projected_x = in_eax(projected_x + scale);
    z = in_ecx(AT(Word, floor_depth, from_edi()));
    AT(long, floor_screen_x, from_edi()) = projected_x;
    projection_inputs(AT(Word, floor_eye_height, from_edi()), scale, z);
}

#pragma aux publish_floor_projected_y parm [eax] value [eax];
int publish_floor_projected_y(Word projected_y)
{
    Word center = in_edx(view_horizon);
    Word x;
    center = in_edx(center << 16);
    projected_y = in_eax(projected_y + center);
    x = in_ecx(AT(long, floor_screen_x, from_edi()));
    AT(long, floor_screen_y, from_edi()) = projected_y;
    return (long)x >= 0;
}

void clip_floor_screen_y_minimum(void)
{
    Word offset = in_eax(from_esi() << 2);
    if (AT(long, floor_screen_y, offset) < 0)
        AT(long, floor_screen_y, offset) = in_edi(0);
}

#define CLIP_MAXIMUM(name, limit, array)           \
    void name(void)                               \
    {                                             \
        Word offset, value;                       \
        offset = in_eax(from_esi());              \
        value = in_edx(limit);                    \
        offset = in_eax(offset << 2);             \
        value = in_edx(value << 16);              \
        if ((long)value < AT(long, array, offset)) \
            AT(long, array, offset) = value;      \
    }

CLIP_MAXIMUM(clip_floor_screen_x_maximum, viewport_width, floor_screen_x)
CLIP_MAXIMUM(clip_floor_screen_y_maximum, view_height, floor_screen_y)

#pragma aux track_floor_screen_left parm [eax];
void track_floor_screen_left(long current)
{
    volatile FloorProjectionFrame frame;
    Word offset = in_eax(from_esi() << 2);
    long first, x;
    use_frame(&frame);
    frame.left = current;
    first = in_ecx(frame.left);
    x = in_edx(AT(long, floor_screen_x, offset));
    if (x < first) {
        frame.left = x;
        frame.left_index = from_esi();
    }
}

#pragma aux track_floor_screen_right parm [eax];
void track_floor_screen_right(long current)
{
    volatile FloorProjectionFrame frame;
    Word offset = in_eax(from_esi() << 2);
    long last, x;
    use_frame(&frame);
    frame.right = current;
    last = in_edi(frame.right);
    x = in_edx(AT(long, floor_screen_x, offset));
    if (x > last) {
        frame.right = x;
        frame.right_index = from_esi();
    }
}


void clear_floor_negative_x(void)
{
    AT(long, floor_screen_x, from_edi()) = in_eax(0);
}
