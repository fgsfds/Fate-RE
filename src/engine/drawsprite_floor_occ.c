/* Cull floor-sprite occluders and compare the sprite with the wall line. */
typedef unsigned long Word;
typedef struct { Word x, y; } FloorOcclusionSprite;
typedef struct {
    unsigned char pad0[0x24];
    Word y2, x2, y1, x1;
    unsigned char pad1[4];
    Word record;
    Word mode_index;
    long clip_last, clip_first;
    long last, first;
    unsigned char pad3[0x18];
    long depth;
    const volatile FloorOcclusionSprite *sprite;
} FloorOcclusionFrame;

extern const volatile long occlusion_order[], occlusion_first[], occlusion_last[];
extern const volatile long depth_at_first[], depth_at_last[];
extern const volatile short occluding_wall[], wall_point2[];
extern const volatile unsigned char occlusion_type[];
extern const volatile short occlusion_rows[];
extern volatile short lower_wall[];
extern const volatile Word wall_x[], wall_y[];
extern Word in_eax(Word), in_ebx(Word), in_ecx(Word), in_edx(Word), in_esi(Word);
#pragma aux in_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];
extern Word from_ebp(void), from_ebx(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
extern void use_frame(volatile FloorOcclusionFrame *);
#pragma aux use_frame = "" parm [edi] modify exact [];

#define AT(type, array, offset) (*(const volatile type *)((const volatile unsigned char *)(array) + (offset)))

#pragma aux floor_occluder_overlaps_right parm [ecx] [edx];
int floor_occluder_overlaps_right(Word index, long last)
{
    volatile FloorOcclusionFrame frame;
    Word record;
    use_frame(&frame);
    frame.last = last;
    record = in_eax(occlusion_order[index]);
    frame.record = record;
    record = in_eax(record << 2);
    last = in_ecx(frame.last);
    return last >= AT(long, occlusion_first, record);
}

#pragma aux floor_occluder_overlaps_left parm [eax] [edx];
int floor_occluder_overlaps_left(Word record, long first)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.first = first;
    first = in_esi(frame.first);
    return first <= AT(long, occlusion_last, record);
}

#pragma aux floor_occluder_near_depth parm [eax] [edx];
int floor_occluder_near_depth(Word record, long depth)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.depth = depth;
    depth = in_edx(frame.depth);
    return depth > AT(long, depth_at_last, record);
}

#pragma aux floor_occluder_far_depth parm [eax] [edx];
int floor_occluder_far_depth(Word record, long depth)
{
    return depth > AT(long, depth_at_first, record);
}

void save_floor_first_wall_x(void)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.x1 = in_eax(AT(Word, wall_x, from_ebp()));
}

#pragma aux read_floor_first_wall_y value [eax];
Word read_floor_first_wall_y(void)
{
    return AT(Word, wall_y, from_ebp());
}

#pragma aux floor_occluder_next_wall value [ebp];
Word floor_occluder_next_wall(void)
{
    return (Word)AT(short, wall_point2, from_ebp()) << 5;
}

#pragma aux save_floor_first_wall_y parm [eax];
void save_floor_first_wall_y(Word y)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.y1 = y;
}

#pragma aux save_floor_second_vertex parm [edx];
void save_floor_second_vertex(Word first_x)
{
    volatile FloorOcclusionFrame frame;
    Word y;
    use_frame(&frame);
    frame.x1 = first_x;
    frame.x2 = in_eax(AT(Word, wall_x, from_ebp()));
    y = in_eax(AT(Word, wall_y, from_ebp()));
    in_ebx(frame.x1);
    frame.y2 = y;
}

#pragma aux floor_occluder_perpendicular_y parm [eax] [ecx] [edx] value [ebp];
Word floor_occluder_perpendicular_y(const volatile FloorOcclusionSprite *sprite, Word y1, Word y2)
{
    volatile FloorOcclusionFrame frame;
    Word distance_x;
    use_frame(&frame);
    frame.sprite = sprite;
    frame.y1 = y1;
    frame.y2 = y2;
    sprite = (const volatile FloorOcclusionSprite *)in_edx((Word)frame.sprite);
    y1 = in_esi(frame.y1);
    distance_x = in_edx(sprite->x);
    y2 = in_eax(frame.y2);
    distance_x = in_edx(distance_x - from_ebx());
    y2 = in_eax(y2 - y1);
    y2 = in_eax(y2 * distance_x);
    return from_ebp() - y2;
}


#pragma aux floor_occluder_record_in_ebp parm [eax] value [ebp];
Word floor_occluder_record_in_ebp(Word record)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.record = record;
    return frame.record;
}

#pragma aux floor_occluder_wall_index value [ebp];
Word floor_occluder_wall_index(void)
{
    return (Word)occluding_wall[from_ebp()] << 5;
}

#pragma aux stage_perpendicular_x parm [eax] [edx] [ecx];
void stage_perpendicular_x(const volatile FloorOcclusionSprite *sprite, Word y1, Word x2)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.sprite = sprite;
    frame.y1 = y1;
    frame.x2 = x2;
    in_eax((Word)frame.sprite);
    in_edx(frame.y1);
    in_ecx(frame.x2);
}

#pragma aux second_wall_x_in_ebp parm [eax] value [ebp];
Word second_wall_x_in_ebp(Word x)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.x2 = x;
    return frame.x2;
}

#pragma aux perpendicular_along_x parm [eax] [edx] value [ebp];
Word perpendicular_along_x(Word y, Word wall_y)
{
    return (from_ebp() - from_ebx()) * in_eax(y - wall_y);
}

#pragma aux load_sprite_y_for_perpendicular parm [eax] value [eax];
Word load_sprite_y_for_perpendicular(const volatile FloorOcclusionSprite *sprite)
{
    return sprite->y;
}

#pragma aux all_occluder_depths_before_floor value [ebp];
long all_occluder_depths_before_floor(void)
{
    return -1L;
}

#pragma aux floor_occluder_is_in_front value [eax];
int floor_occluder_is_in_front(void)
{
    return (long)from_ebp() < 0;
}

#pragma aux floor_occluder_record_offset parm [eax] value [eax];
Word floor_occluder_record_offset(Word record)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.record = record;
    return frame.record << 2;
}

#pragma aux floor_occluder_sector_wall parm [eax] value [eax];
Word floor_occluder_sector_wall(Word record)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.record = record;
    return (Word)occluding_wall[in_eax(frame.record)] << 5;
}

#pragma aux floor_occluder_sprite_sector parm [edx] value [bx];
short floor_occluder_sprite_sector(const volatile short *sprite)
{
    return sprite[12];
}

extern short floor_sector_in_bx(void);
#pragma aux floor_sector_in_bx = "" value [bx] modify exact [];
extern const volatile short wall_nextsector[];

#pragma aux floor_occluder_sector_matches parm [eax];
int floor_occluder_sector_matches(Word wall)
{
    return floor_sector_in_bx() == AT(short, wall_nextsector, wall);
}

#pragma aux clamp_floor_clip_first parm [eax] [edx] value [eax];
long clamp_floor_clip_first(Word record, long first)
{
    volatile FloorOcclusionFrame frame;
    long wall_first;
    use_frame(&frame);
    frame.first = first;
    first = in_ecx(frame.first);
    wall_first = in_edx(AT(long, occlusion_first, record));
    if (wall_first > first)
        return wall_first;
    return first;
}

#pragma aux clamp_floor_clip_last parm [eax] [edx] value [eax];
long clamp_floor_clip_last(Word record, long last)
{
    volatile FloorOcclusionFrame frame;
    long wall_last;
    use_frame(&frame);
    frame.last = last;
    last = in_esi(frame.last);
    wall_last = in_edx(AT(long, occlusion_last, record));
    if (wall_last < last)
        return wall_last;
    return last;
}

#pragma aux save_floor_clip_first parm [eax];
void save_floor_clip_first(long first)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.clip_first = first;
}

extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = "" parm [dl] value [dl] modify exact [];

#pragma aux stage_floor_clip_mode parm [eax] [edx];
int stage_floor_clip_mode(long last, Word mode_index)
{
    volatile FloorOcclusionFrame frame;
    unsigned char mode;
    use_frame(&frame);
    frame.mode_index = mode_index;
    mode_index = in_edx(frame.mode_index);
    mode = in_dl(occlusion_type[mode_index]);
    frame.clip_last = last;
    return mode < 1;
}

#pragma aux floor_solid_has_columns parm [eax] [edx] value [ecx];
int floor_solid_has_columns(long last, long first)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.clip_first = first;
    first = in_edx(frame.clip_first);
    return last >= first;
}

#pragma aux floor_solid_first_edge parm [edx] [eax];
int floor_solid_first_edge(long first, long visible_first)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.first = visible_first;
    return first == frame.first;
}

#pragma aux floor_solid_last_edge parm [eax] [edx];
int floor_solid_last_edge(long last, long visible_last)
{
    volatile FloorOcclusionFrame frame;
    use_frame(&frame);
    frame.last = visible_last;
    return last == frame.last;
}

extern Word place_floor_fill_pointer(Word);
#pragma aux place_floor_fill_pointer = "" parm [edi] value [edi] modify exact [];
extern void floor_fill_inputs(Word, Word, Word);
#pragma aux floor_fill_inputs = "" parm [eax] [ecx] [edi] modify exact [];

#pragma aux prepare_floor_solid_fill parm [eax] [edx];
void prepare_floor_solid_fill(Word last, Word first)
{
    volatile FloorOcclusionFrame frame;
    Word count, zero, pointer;
    use_frame(&frame);
    frame.clip_last = last;
    frame.clip_first = first;
    last = in_ecx(frame.clip_last);
    first = in_esi(frame.clip_first);
    count = in_ecx(last - first);
    zero = in_eax(0);
    count = in_ecx(count * 2UL);
    pointer = place_floor_fill_pointer(first * 2UL);
    count = in_ecx(count + 2UL);
    floor_fill_inputs(zero, count, pointer + (Word)lower_wall);
}

extern void floor_row_addresses(Word, Word);
#pragma aux floor_row_addresses = "" parm [edx] [ebx] modify exact [];

#pragma aux floor_lower_row_addresses parm [eax];
void floor_lower_row_addresses(Word initial)
{
    Word column = from_ebp();
    Word row = in_edx(initial + column);
    row = in_edx(row * 2UL);
    floor_row_addresses(row, column * 2UL);
}

extern short in_si(short), floor_row_in_si(void);
#pragma aux in_si = "" parm [si] value [si] modify exact [];
#pragma aux floor_row_in_si = "" value [si] modify exact [];

#pragma aux read_floor_lower_occluder parm [edx];
void read_floor_lower_occluder(Word row)
{
    in_si(AT(short, occlusion_rows, row));
}

#pragma aux floor_lower_occluder_needed parm [ebx];
int floor_lower_occluder_needed(Word column)
{
    return floor_row_in_si() < AT(short, lower_wall, column);
}

#pragma aux apply_floor_lower_occluder parm [ebx];
void apply_floor_lower_occluder(Word column)
{
    *(volatile short *)((volatile unsigned char *)lower_wall + column) = floor_row_in_si();
}
