/* Clamp floor-sprite scan columns to the active view window. */
typedef unsigned long Word;
typedef struct {
    unsigned char pad0[0xc];
    Word max_x;
    unsigned char pad1[4];
    Word min_x;
    unsigned char pad2[0x24];
    long occluder;
    unsigned char pad3[8];
    long right, left;
} FloorWindowFrame;

extern const volatile long window_x, window_y, occlusion_count;
extern const volatile short start_upper[], start_lower[];
extern volatile short upper_wall[], lower_wall[];

extern Word in_eax(Word), in_ecx(Word), in_edx(Word), in_esi(Word), in_edi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern Word from_ebp(void), from_esi(void), from_edi(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern void use_frame(volatile FloorWindowFrame *);
#pragma aux use_frame = "" parm [ebx] modify exact [];

#pragma aux setup_floor_left_window parm [eax];
void setup_floor_left_window(Word min_x)
{
    volatile FloorWindowFrame frame;
    use_frame(&frame);
    frame.min_x = min_x;
    min_x = in_eax(frame.min_x);
    frame.left = (long)(min_x + 65535UL) >> 16;
}

#pragma aux setup_floor_right_window parm [eax];
void setup_floor_right_window(Word max_x)
{
    volatile FloorWindowFrame frame;
    use_frame(&frame);
    frame.max_x = max_x;
    max_x = in_eax(frame.max_x);
    max_x = in_eax(max_x + 65535UL);
    in_edi(window_y);
    max_x = in_eax((long)max_x >> 16);
    in_esi(window_y);
    frame.right = max_x;
}

#pragma aux first_window_column parm [eax] value [ebp];
Word first_window_column(Word left)
{
    volatile FloorWindowFrame frame;
    use_frame(&frame);
    frame.left = left;
    return frame.left;
}

#pragma aux last_window_column parm [eax] value [ecx];
Word last_window_column(Word right)
{
    volatile FloorWindowFrame frame;
    use_frame(&frame);
    frame.right = right;
    return frame.right;
}

#pragma aux floor_window_upper value [eax];
long floor_window_upper(void)
{
    long x = in_eax(window_x);
    long clip, row;
    x = in_eax(x + from_ebp());
    clip = in_edx(start_upper[x]);
    row = in_eax(upper_wall[from_ebp()]);
    clip = in_edx(clip - from_esi());
    if (row > clip)
        return row;
    return clip;
}

#pragma aux floor_window_lower parm [eax] value [edx];
long floor_window_lower(long top)
{
    long x = in_edx(window_x);
    long clip, row;
    x = in_edx(x + from_ebp());
    upper_wall[from_ebp()] = (short)top;
    clip = in_edx(start_lower[x]);
    row = in_eax(lower_wall[from_ebp()]);
    clip = in_edx(clip - from_edi());
    if (row >= clip)
        return clip;
    return row;
}

#pragma aux publish_clamped_floor_lower parm [edx];
void publish_clamped_floor_lower(long row)
{
    lower_wall[from_ebp() - 1] = (short)row;
}

#pragma aux floor_window_has_columns parm [ecx] value [eax];
int floor_window_has_columns(long end)
{
    return (long)from_ebp() <= end;
}

void start_floor_occluder_loop(void)
{
    volatile FloorWindowFrame frame;
    use_frame(&frame);
    frame.occluder = in_eax(occlusion_count) - 1UL;
}
