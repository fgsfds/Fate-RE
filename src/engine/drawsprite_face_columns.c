/* Prepare face-sprite columns and hand them to the existing rasterizers. */
typedef struct {
    unsigned char before_last[0x48];
    long last, first;
    unsigned char before_flags[0x14];
    unsigned long flags;
    long depth;
    unsigned char before_byte_offset[4];
    unsigned long byte_offset;
    unsigned char before_texture[0x10];
    unsigned long texture_start;
    unsigned char before_step[4];
    unsigned long texture_step;
    unsigned char before_owner[0x30];
    long owner;
} FaceColumnsFrame;

typedef union {
    unsigned long raw;
    unsigned char bytes[4];
} ModeWord;

extern long texture_columns[], depth_columns[];
extern short upper_clip[], lower_clip[];
extern volatile long viewing_range;
extern volatile unsigned char mark_sprite_mode, sprite_visibility[];
extern const volatile unsigned char visibility_bit[];
extern void maskwallscan(long, long, short *, short *, long *, long *);
#pragma aux maskwallscan parm [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx esi edi];
extern void transmaskwallscan(long, long);
#pragma aux transmaskwallscan parm [eax] [edx] modify exact [eax ebx ecx edx esi edi];
extern void frame_address(volatile FaceColumnsFrame *);
#pragma aux frame_address = "" parm [ebx] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long in_edi(unsigned long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long span_in_ebp(void);
#pragma aux span_in_ebp = "" value [ebp] modify exact [];
extern unsigned long texture_step_in_esi(void);
#pragma aux texture_step_in_esi = "" value [esi] modify exact [];
extern unsigned long column_in_edi(void);
#pragma aux column_in_edi = "" value [edi] modify exact [];
extern unsigned char in_dh(unsigned char);
#pragma aux in_dh = "" parm [dh] value [dh] modify exact [];
extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = "" parm [dl] value [dl] modify exact [];

#pragma aux face_last_column parm [eax] value [ebp];
long face_last_column(long last)
{
    volatile FaceColumnsFrame frame;
    frame_address(&frame);
    frame.last = last;
    return frame.last;
}

#pragma aux face_first_and_step parm [eax] [edx] value [esi];
unsigned long face_first_and_step(long first, unsigned long step)
{
    volatile FaceColumnsFrame frame;
    frame_address(&frame);
    frame.first = first;
    frame.texture_step = step;
    first = in_edi(frame.first);
    return frame.texture_step;
}

#pragma aux face_column_count parm [edi] value [ebp];
unsigned long face_column_count(unsigned long first)
{
    return span_in_ebp() - first + 1UL;
}

#pragma aux column_byte_offset parm [edi];
void column_byte_offset(unsigned long first)
{
    volatile FaceColumnsFrame frame;
    frame_address(&frame);
    frame.byte_offset = in_eax(in_eax(first) << 2);
}

extern void expose_columns(volatile long *, unsigned long, unsigned long, unsigned long);
#pragma aux expose_columns = "" parm [eax] [edx] [ebx] [ecx] modify exact [];

#pragma aux texture_fill_inputs parm [eax] [edx];
void texture_fill_inputs(unsigned long offset, unsigned long start)
{
    volatile FaceColumnsFrame frame;
    unsigned long count, pointer;
    frame_address(&frame);
    frame.byte_offset = offset;
    frame.texture_start = start;
    pointer = in_eax((unsigned long)texture_columns);
    offset = in_edx(frame.byte_offset);
    count = in_ecx(span_in_ebp());
    pointer = in_eax(pointer + offset);
    start = in_edx(frame.texture_start);
    expose_columns((volatile long *)pointer, start, in_ebx(count), in_ecx(count >> 1));
}

#pragma aux fill_texture_pair parm [eax] [edx] [ecx];
void fill_texture_pair(volatile long *destination, unsigned long phase, unsigned long pairs)
{
    do {
        unsigned long step = texture_step_in_esi();
        unsigned long next = in_edi(phase + step);
        destination[0] = (long)in_edx((long)phase >> 16);
        phase = in_edx(next + step);
        destination[1] = (long)in_edi((long)next >> 16);
        destination = (volatile long *)in_eax((unsigned long)destination);
        destination = (volatile long *)in_eax((unsigned long)(destination + 2));
    } while (--pairs);
}

#pragma aux emit_texture_tail parm [eax] [edx];
void emit_texture_tail(volatile long *destination, unsigned long phase)
{
    *destination = (long)in_edx((long)phase >> 16);
}

extern void face_depth_ready(long, long, long *);
#pragma aux face_depth_ready = "" parm [eax] [ebx] [edi] modify exact [];

#pragma aux face_depth_inputs parm [eax];
void face_depth_inputs(long depth)
{
    volatile FaceColumnsFrame frame;
    long range;
    frame_address(&frame);
    frame.depth = depth;
    depth = in_eax(frame.depth);
    range = in_ebx(viewing_range);
    face_depth_ready(depth, range, depth_columns);
}

extern void expose_depth_fill(unsigned long, unsigned long, volatile long *);
#pragma aux expose_depth_fill = "" parm [ebx] [ecx] [edi] modify exact [];

#pragma aux face_depth_fill parm [eax];
void face_depth_fill(unsigned long offset)
{
    volatile FaceColumnsFrame frame;
    unsigned long count;
    frame_address(&frame);
    frame.byte_offset = offset;
    offset = in_ebx(frame.byte_offset);
    count = in_ecx(span_in_ebp());
    expose_depth_fill(offset, count, (volatile long *)in_edi(column_in_edi() + offset));
}

#pragma aux face_translucent_flag parm [eax] value [eax];
int face_translucent_flag(unsigned long flags)
{
    volatile FaceColumnsFrame frame;
    frame_address(&frame);
    frame.flags = flags;
    return (*(volatile unsigned char *)&frame.flags & 2) != 0;
}

#pragma aux face_opaque_draw parm [eax] [edx];
void face_opaque_draw(long first, long last)
{
    volatile FaceColumnsFrame frame;
    frame_address(&frame);
    frame.first = first;
    frame.last = last;
    maskwallscan(frame.first, frame.last, upper_clip, lower_clip, depth_columns, texture_columns);
}

#pragma aux face_translucent_draw parm [eax] [edx];
void face_translucent_draw(long first, long last)
{
    volatile FaceColumnsFrame frame;
    frame_address(&frame);
    frame.first = first;
    frame.last = last;
    transmaskwallscan(frame.first, frame.last);
}

int should_mark_sprite(void)
{
    ModeWord mode;
    mode.raw = in_eax(0);
    mode.bytes[0] = mark_sprite_mode;
    return mode.raw == 1;
}

#pragma aux mark_visible_sprite parm [eax];
void mark_visible_sprite(long owner)
{
    volatile FaceColumnsFrame frame;
    ModeWord bit;
    long byte_index;
    frame_address(&frame);
    frame.owner = owner;
    bit.raw = in_edx(frame.owner);
    bit.bytes[1] = in_dh(0);
    bit.bytes[0] = in_dl(bit.bytes[0] & 7);
    byte_index = in_eax(*(volatile short *)&frame.owner);
    bit.raw = in_edx((short)bit.raw);
    byte_index = in_eax(byte_index >> 3);
    sprite_visibility[byte_index] |= in_dl(visibility_bit[bit.raw]);
}


#pragma aux face_count_in_ebx parm [ecx] value [ebx];
unsigned long face_count_in_ebx(unsigned long count)
{
    return count;
}

/* The two outgoing dwords shift the caller's last-column slot by eight. */
typedef struct {
    unsigned char before_last[0x50];
    long last;
} OpaqueArguments;

extern void call_frame_address(volatile OpaqueArguments *);
#pragma aux call_frame_address = "" parm [edi] modify exact [];
#pragma aux opaque_last_column parm [eax] value [edx];
long opaque_last_column(long last)
{
    volatile OpaqueArguments frame;
    call_frame_address(&frame);
    frame.last = last;
    return frame.last;
}
