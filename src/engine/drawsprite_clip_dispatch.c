/* Prepare the sprite occlusion dispatch and zero-fill handoff. */
typedef struct {
    unsigned char before_record[0x38];
    unsigned long record, list_index, clipped_last, clipped_first;
    unsigned long sprite_last, sprite_first;
} ClipDispatchFrame;

extern short lower_wall[];
extern void frame_address(volatile ClipDispatchFrame *);
#pragma aux frame_address = "" parm [esi] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_edi(unsigned long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long in_ebp(void);
#pragma aux in_ebp = "" value [ebp] modify exact [];
extern unsigned char kind_in_dl(void);
#pragma aux kind_in_dl = "" value [dl] modify exact [];
extern void fill_ready(unsigned long, unsigned long, unsigned long);
#pragma aux fill_ready = "" parm [edi] [ecx] [eax] modify exact [];

#pragma aux load_clip_record parm [eax] value [ebp];
unsigned long load_clip_record(unsigned long record)
{
    volatile ClipDispatchFrame frame;
    frame_address(&frame);
    frame.record = record;
    return frame.record;
}

#pragma aux scale_clip_record value [ebp];
unsigned long scale_clip_record(void)
{
    return in_ebp() << 2;
}

#pragma aux load_clip_index parm [eax] value [eax];
unsigned long load_clip_index(unsigned long index)
{
    volatile ClipDispatchFrame frame;
    frame_address(&frame);
    frame.list_index = index;
    return frame.list_index;
}

#pragma aux scale_clip_index parm [eax] value [eax];
unsigned long scale_clip_index(unsigned long index)
{
    return index * 2UL;
}

int upper_clip_case(void)
{
    return kind_in_dl() <= 1;
}

int lower_clip_case(void)
{
    return kind_in_dl() == 2;
}

int solid_clip_case(void)
{
    return kind_in_dl() == 0;
}

#pragma aux non_empty_clip parm [eax] [edx] value [eax];
int non_empty_clip(long last, long first)
{
    volatile ClipDispatchFrame frame;
    frame_address(&frame);
    frame.clipped_first = first;
    first = in_ecx(frame.clipped_first);
    return last >= first;
}

#pragma aux first_clip_partial parm [ecx] [eax] value [eax];
int first_clip_partial(long first, long sprite_first)
{
    volatile ClipDispatchFrame frame;
    frame_address(&frame);
    frame.sprite_first = sprite_first;
    return first != (long)frame.sprite_first;
}

#pragma aux last_clip_partial parm [eax] [edx] value [eax];
int last_clip_partial(long last, long sprite_last)
{
    volatile ClipDispatchFrame frame;
    frame_address(&frame);
    frame.sprite_last = sprite_last;
    return last != (long)frame.sprite_last;
}

#pragma aux clear_clip_end parm [eax] value [ecx];
unsigned long clear_clip_end(unsigned long last)
{
    volatile ClipDispatchFrame frame;
    frame_address(&frame);
    frame.clipped_last = last;
    return frame.clipped_last;
}

#pragma aux clear_clip_start parm [eax] value [ebp];
unsigned long clear_clip_start(unsigned long first)
{
    volatile ClipDispatchFrame frame;
    frame_address(&frame);
    frame.clipped_first = first;
    return frame.clipped_first;
}

#pragma aux prepare_clip_fill parm [ecx];
void prepare_clip_fill(unsigned long last)
{
    unsigned long first = in_ebp();
    unsigned long count = in_ecx(last - first);
    unsigned long zero = in_eax(0);
    unsigned long destination;
    count = in_ecx(count * 2UL);
    destination = in_edi(first * 2UL);
    count = in_ecx(count + 2UL);
    destination = in_edi(destination + (unsigned long)lower_wall);
    fill_ready(destination, count, zero);
}
