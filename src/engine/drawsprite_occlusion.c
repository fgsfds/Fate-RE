/* Stage and test a sprite occlusion record using the original renderer frame. */
typedef struct { long x, y, z; } SpritePosition;
typedef struct {
    unsigned char before_record[0x38];
    long record, list_index, clipped_last, clipped_first;
    long sprite_last, sprite_first;
    unsigned char before_depth[0x18];
    long depth;
    SpritePosition *sprite;
} OcclusionFrame;

extern const volatile long occlusion_order[];
extern const volatile long occlusion_first[], occlusion_last[];
extern const volatile long depth_at_first[], depth_at_last[];
extern const volatile unsigned char occlusion_type[];
extern const volatile short occluding_wall[];
extern long spritewallfront(SpritePosition *, long);
#pragma aux spritewallfront parm [eax] [edx] value [eax] modify [edx];

extern void frame_address(volatile OcclusionFrame *);
#pragma aux frame_address = "" parm [ecx] modify exact [];
extern void frame_address_ebx(volatile OcclusionFrame *);
#pragma aux frame_address_ebx = "" parm [ebx] modify exact [];
extern long last_column_from_ebp(void);
#pragma aux last_column_from_ebp = "" value [ebp] modify exact [];
extern unsigned long in_eax(unsigned long);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
extern long in_edi(long);
#pragma aux in_edi = "" parm [edi] value [edi] modify exact [];
extern long in_esi(long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = "" parm [dl] value [dl] modify exact [];
extern void clip_type_ready(unsigned char);
#pragma aux clip_type_ready = "" parm [dl] modify exact [];

#pragma aux first_overlap parm [ecx] [edx] value [eax];
int first_overlap(long order_position, long last)
{
    volatile OcclusionFrame frame;
    unsigned long record;
    frame_address_ebx(&frame);
    frame.sprite_last = last;
    record = in_eax(occlusion_order[order_position]);
    frame.record = record;
    record = in_eax(record << 2);
    last = in_esi(frame.sprite_last);
    return last >= *(const volatile long *)((const volatile unsigned char *)occlusion_first + record);
}

#pragma aux last_overlap parm [eax] [edx] value [eax];
int last_overlap(unsigned long scaled_record, long first)
{
    volatile OcclusionFrame frame;
    frame_address(&frame);
    frame.sprite_first = first;
    first = in_edi(frame.sprite_first);
    return first <= *(const volatile long *)((const volatile unsigned char *)occlusion_last + scaled_record);
}

#pragma aux occlusion_depth parm [eax] [edx] value [eax];
int occlusion_depth(unsigned long scaled_record, long depth)
{
    volatile OcclusionFrame frame;
    frame_address(&frame);
    frame.depth = depth;
    depth = in_edx(frame.depth);
    return depth > *(const volatile long *)((const volatile unsigned char *)depth_at_last + scaled_record) ||
           depth > *(const volatile long *)((const volatile unsigned char *)depth_at_first + scaled_record);
}

#pragma aux facing_occluder parm [edx] [eax] value [eax];
int facing_occluder(long record, SpritePosition *sprite)
{
    volatile OcclusionFrame frame;
    frame_address(&frame);
    frame.record = record;
    frame.sprite = sprite;
    record = in_edx(frame.record);
    sprite = (SpritePosition *)in_eax((unsigned long)frame.sprite);
    return spritewallfront(sprite, occluding_wall[record]) != 0;
}

#pragma aux repeated_depth parm [eax] [edx] value [eax];
int repeated_depth(unsigned long record, long depth)
{
    volatile OcclusionFrame frame;
    frame_address(&frame);
    frame.record = record;
    frame.depth = depth;
    record = in_eax(frame.record);
    record = in_eax(record << 2);
    depth = in_edx(frame.depth);
    return depth > *(const volatile long *)((const volatile unsigned char *)depth_at_last + record) &&
           depth > *(const volatile long *)((const volatile unsigned char *)depth_at_first + record);
}

#pragma aux clipped_first_column parm [eax] [edx] value [eax];
long clipped_first_column(unsigned long record, long first)
{
    volatile OcclusionFrame frame;
    long boundary;
    frame_address(&frame);
    frame.record = record;
    frame.sprite_first = first;
    record = in_eax(frame.record);
    record = in_eax(record << 2);
    first = in_edi(frame.sprite_first);
    boundary = in_edx(*(const volatile long *)((const volatile unsigned char *)occlusion_first + record));
    return boundary > first ? boundary : first;
}

#pragma aux clipped_last_column parm [eax] [edx] value [eax];
long clipped_last_column(unsigned long record, long last)
{
    volatile OcclusionFrame frame;
    long boundary;
    frame_address(&frame);
    frame.record = record;
    frame.sprite_last = last;
    record = in_eax(frame.record);
    record = in_eax(record << 2);
    last = in_esi(frame.sprite_last);
    boundary = in_edx(*(const volatile long *)((const volatile unsigned char *)occlusion_last + record));
    return boundary < last ? boundary : last;
}

#pragma aux save_occlusion_first parm [eax];
void save_occlusion_first(long first)
{
    volatile OcclusionFrame frame;
    frame_address(&frame);
    frame.clipped_first = first;
}

#pragma aux finish_occlusion_range parm [eax] [edx] value [eax];
int finish_occlusion_range(long last, long list_index)
{
    volatile OcclusionFrame frame;
    unsigned char kind;
    frame_address(&frame);
    frame.list_index = list_index;
    list_index = in_edx(frame.list_index);
    kind = in_dl(occlusion_type[list_index]);
    frame.clipped_last = last;
    return kind >= 1;
}


#pragma aux sprite_last_in_ebp parm [eax] value [ebp];
long sprite_last_in_ebp(long last)
{
    volatile OcclusionFrame frame;
    frame_address(&frame);
    frame.sprite_last = last;
    return frame.sprite_last;
}

#pragma aux compare_wall_last parm [edx] value [eax];
int compare_wall_last(long boundary)
{
    return boundary < last_column_from_ebp();
}

#pragma aux clipped_column_in_eax parm [edx] value [eax];
long clipped_column_in_eax(long boundary)
{
    return boundary;
}

#pragma aux last_column_in_eax value [eax];
long last_column_in_eax(void)
{
    return last_column_from_ebp();
}
