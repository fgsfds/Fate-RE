/* Cull invisible wall occluders and select their column clipping operation. */
typedef unsigned long Word;
typedef struct {
    unsigned char pad0[0x3c];
    long record_index, last, first;
} WallColumnFrame;

extern const volatile long left_screen, right_screen;
extern const volatile long occlusion_first[];
extern const volatile short occlusion_offsets[];
extern const volatile unsigned char occlusion_type[];
extern volatile short lower_wall[];
extern Word live_ebp(void);
#pragma aux live_ebp = "" value [ebp] modify exact [];
extern void frame_address(volatile WallColumnFrame *);
#pragma aux frame_address = "" parm [edi] modify exact [];
extern Word in_eax(Word), in_ecx(Word), in_edx(Word), in_esi(Word), in_edi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];

#pragma aux wall_occluder_is_visible value [eax];
int wall_occluder_is_visible(void)
{
    return (long)live_ebp() < 0;
}

#pragma aux clip_wall_first parm [eax];
void clip_wall_first(long first)
{
    volatile WallColumnFrame frame;
    long left;
    frame_address(&frame);
    frame.first = first;
    first = in_eax(frame.first);
    left = in_ecx(left_screen);
    if (first < left)
        frame.first = left;
}

#pragma aux clip_wall_last parm [eax];
void clip_wall_last(long last)
{
    volatile WallColumnFrame frame;
    long right;
    frame_address(&frame);
    frame.last = last;
    last = in_eax(frame.last);
    right = in_esi(right_screen);
    if (last > right)
        frame.last = right;
}

extern void have_clip_type(unsigned char);
#pragma aux have_clip_type = "" parm [dl] modify exact [];
#pragma aux wall_occlusion_mode parm [eax];
void wall_occlusion_mode(long index)
{
    volatile WallColumnFrame frame;
    frame_address(&frame);
    frame.record_index = index;
    index = in_edx(frame.record_index);
    have_clip_type(occlusion_type[index]);
}

#pragma aux scale_wall_occlusion_index value [ebp];
Word scale_wall_occlusion_index(void)
{
    return live_ebp() * 2UL;
}

#pragma aux read_wall_occlusion_index parm [eax] value [ebp];
Word read_wall_occlusion_index(Word index)
{
    volatile WallColumnFrame frame;
    frame_address(&frame);
    frame.record_index = index;
    return frame.record_index;
}

#pragma aux has_solid_wall_interval parm [eax] [edx];
int has_solid_wall_interval(long first, long last)
{
    volatile WallColumnFrame frame;
    frame_address(&frame);
    frame.first = first;
    frame.last = last;
    first = in_eax(frame.first);
    last = in_edx(frame.last);
    return first <= last;
}

#pragma aux solid_wall_covers_left_edge parm [eax] value [ecx];
int solid_wall_covers_left_edge(long first)
{
    return first == left_screen;
}

#pragma aux solid_wall_covers_right_edge parm [edx] value [edx];
int solid_wall_covers_right_edge(long last)
{
    return last == right_screen;
}

extern void fill_wall_columns(Word, Word);
#pragma aux fill_wall_columns = "" parm [edi] [ecx] modify exact [];
#pragma aux solid_wall_fill_inputs parm [eax] [edx];
void solid_wall_fill_inputs(Word last, Word first)
{
    volatile WallColumnFrame frame;
    Word length, destination;
    frame_address(&frame);
    frame.last = last;
    frame.first = first;
    last = in_eax(frame.last);
    first = in_esi(frame.first);
    length = in_eax((last - first) * 2UL);
    destination = in_edi(first * 2UL);
    length = in_ecx(length + 2);
    fill_wall_columns(destination + (Word)lower_wall, length);
}

#define AT(type, array, offset) (*(const volatile type *)((const volatile char *)(array) + (offset)))

#pragma aux wall_occlusion_rows_offset value [edx];
Word wall_occlusion_rows_offset(void)
{
    return AT(short, occlusion_offsets, live_ebp());
}

#pragma aux upper_wall_rows_first parm [eax] value [ebp];
Word upper_wall_rows_first(Word record_offset)
{
    return AT(long, occlusion_first, record_offset);
}

#pragma aux upper_wall_rows_base parm [edx] value [eax];
Word upper_wall_rows_base(Word row_offset)
{
    return in_eax(row_offset) - live_ebp();
}

#pragma aux lower_wall_rows_first parm [eax] value [edi];
Word lower_wall_rows_first(Word record_offset)
{
    return AT(long, occlusion_first, record_offset);
}

#pragma aux lower_wall_rows_base parm [edx] [edi] value [eax];
Word lower_wall_rows_base(Word row_offset, Word first)
{
    return in_eax(row_offset) - first;
}

#pragma aux read_last_wall_occlusion_column parm [eax] value [edi];
Word read_last_wall_occlusion_column(Word last)
{
    volatile WallColumnFrame frame;
    extern void use_frame_ecx(volatile WallColumnFrame *);
#pragma aux use_frame_ecx = "" parm [ecx] modify exact [];
    use_frame_ecx(&frame);
    frame.last = last;
    return frame.last;
}

#pragma aux more_lower_wall_occlusion_columns parm [edi];
int more_lower_wall_occlusion_columns(long last)
{
    return (long)live_ebp() <= last;
}


#pragma aux solid_fill_at_least_four parm [ecx];
int solid_fill_at_least_four(Word count)
{
    return count >= 4UL;
}

extern unsigned char byte_count_in_cl(void), byte_count_in_bl(void);
#pragma aux byte_count_in_cl = "" value [cl] modify exact [];
#pragma aux byte_count_in_bl = "" value [bl] modify exact [];

int solid_fill_byte_tail(void)
{
    return (byte_count_in_cl() & 1) != 0;
}

#pragma aux solid_fill_decrement_byte parm [ecx] value [ecx];
Word solid_fill_decrement_byte(Word count)
{
    return count - 1UL;
}

#pragma aux solid_fill_decrement_word parm [ecx] value [ecx];
Word solid_fill_decrement_word(Word count)
{
    return count - 2UL;
}

#pragma aux solid_fill_word_count parm [ecx] value [ecx];
Word solid_fill_word_count(Word count)
{
    return count >> 1;
}

#pragma aux solid_fill_dword_count parm [ecx] value [ecx];
Word solid_fill_dword_count(Word count)
{
    return count >> 2;
}

#pragma aux solid_fill_save_tail parm [ecx] value [ebx];
Word solid_fill_save_tail(Word count)
{
    return count;
}

int solid_fill_word_tail(void)
{
    return (byte_count_in_bl() & 2) != 0;
}

int solid_fill_byte_remainder(void)
{
    return (byte_count_in_bl() & 1) != 0;
}
