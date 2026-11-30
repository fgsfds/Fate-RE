/* Apply the stored upper or lower occlusion rows to a sprite column. */
typedef struct {
    unsigned char before_record[0x3c];
    unsigned long list_index;
    long last, first;
} ClipListFrame;

extern const volatile short occlusion_rows[], occlusion_offsets[];
extern const volatile long occlusion_first[];
extern volatile short upper_wall[], lower_wall[];
extern unsigned long column_in_ebp(void);
#pragma aux column_in_ebp = "" value [ebp] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern short in_si(short);
#pragma aux in_si = "" parm [si] value [si] modify exact [];
extern void indexed_column(unsigned long, unsigned long);
#pragma aux indexed_column = "" parm [ebx] [edx] modify exact [];
extern void frame_address(volatile ClipListFrame *);
#pragma aux frame_address = "" parm [ecx] modify exact [];
extern unsigned long record_in_ebp(void);
#pragma aux record_in_ebp = "" value [ebp] modify exact [];

#pragma aux clip_column_offsets parm [eax];
void clip_column_offsets(unsigned long base)
{
    unsigned long index = in_ebx(base + column_in_ebp());
    unsigned long output;
    index = in_ebx(index * 2UL);
    output = in_edx(column_in_ebp() * 2UL);
    indexed_column(index, output);
}

extern short row_in_si(void);
#pragma aux row_in_si = "" value [si] modify exact [];
extern void row_ready(short);
#pragma aux row_ready = "" parm [si] modify exact [];

#pragma aux read_clip_row parm [ebx];
void read_clip_row(unsigned long source)
{
    row_ready(*(const volatile short *)((const volatile unsigned char *)occlusion_rows + source));
}

#pragma aux upper_clip_needed parm [edx] value [eax];
int upper_clip_needed(unsigned long output)
{
    return row_in_si() > *(const volatile short *)((const volatile unsigned char *)upper_wall + output);
}

#pragma aux lower_clip_needed parm [edx] value [eax];
int lower_clip_needed(unsigned long output)
{
    return row_in_si() < *(const volatile short *)((const volatile unsigned char *)lower_wall + output);
}

#pragma aux store_upper_clip parm [edx];
void store_upper_clip(unsigned long output)
{
    *(volatile short *)((volatile unsigned char *)upper_wall + output) = row_in_si();
}

#pragma aux store_lower_clip parm [edx];
void store_lower_clip(unsigned long output)
{
    *(volatile short *)((volatile unsigned char *)lower_wall + output) = row_in_si();
}

#pragma aux setup_upper_base parm [eax] value [eax];
unsigned long setup_upper_base(unsigned long entry)
{
    unsigned long offset = in_eax(*(const volatile short *)((const volatile unsigned char *)occlusion_offsets + entry));
    unsigned long first = in_ebx(*(const volatile long *)((const volatile unsigned char *)occlusion_first + record_in_ebp()));
    return offset - first;
}

#pragma aux setup_lower_base parm [eax] value [eax];
unsigned long setup_lower_base(unsigned long entry)
{
    unsigned long offset = in_eax(*(const volatile short *)((const volatile unsigned char *)occlusion_offsets + entry));
    unsigned long first = in_edx(*(const volatile long *)((const volatile unsigned char *)occlusion_first + record_in_ebp()));
    return offset - first;
}

#pragma aux load_first_column parm [eax] value [ebp];
long load_first_column(long first)
{
    volatile ClipListFrame frame;
    frame_address(&frame);
    frame.first = first;
    return frame.first;
}

#pragma aux apply_clip_predicate parm [eax] value [eax];
int apply_clip_predicate(long last)
{
    volatile ClipListFrame frame;
    frame_address(&frame);
    frame.last = last;
    return (long)column_in_ebp() <= frame.last;
}

#pragma aux decrement_clip_list parm [eax] value [ecx];
long decrement_clip_list(unsigned long index)
{
    volatile ClipListFrame frame;
    frame_address(&frame);
    frame.list_index = index;
    --frame.list_index;
    return frame.list_index;
}


#pragma aux advance_clipped_column value [ebp];
unsigned long advance_clipped_column(void)
{
    return column_in_ebp() + 1UL;
}
