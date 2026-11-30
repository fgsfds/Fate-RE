/* Bound wall-aligned sprites and form their horizontal collision segments.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SectorWord;
typedef struct {
    Dword z, y, x;
    unsigned char before_cross_x[0x14];
    Dword axis_y, axis_x, sprite_z;
    Dword max_x;
    Dword wall_hit_tag;
    Dword wall_end, sector_cursor, delta_y, delta_x;
    Dword min_y, min_x, max_y, mid_y, mid_x, radius, wall_delta_y;
    Dword sprite_flags;
    Dword end_y, end_x;
    SectorWord wall_index;
    Dword start_y, start_x, pending_sector;
    unsigned char blocks;
    unsigned char before_arguments[0x13];
    Dword goal_y;
    SectorWord first_sector;
    Dword wall_distance;
    Dword ceiling_clearance, floor_clearance;
    unsigned char mode;
} ClipLinesFrame;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
extern Dword from_esi(void), from_edi(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern short from_ax(void);
#pragma aux from_ax = "" value [ax] modify exact [];

extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];







typedef struct {
    Dword x, y, z;
    short flags, tile;
    unsigned char shade, palette, clip_distance, filler, x_repeat;
    unsigned char y_repeat;
    signed char x_offset, y_offset;
    unsigned char before_angle[4];
    short angle;
    unsigned char unused[14];
} ClipSprite;


extern const volatile short range_tile_height[], range_tile_width[], range_sine[];
extern const volatile Dword range_tile_animation[];
extern unsigned char al(unsigned char), dl(unsigned char), from_al(void);
extern Dword from_edx(void);
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];

int clip_wall_sprite_is_centered(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword tile = ecx(sprite->tile);
    Dword height;
    edx(0);
    height = ecx(range_tile_height[tile]);
    dl(sprite->y_repeat);
    height = ecx(height * from_edx());
    al(((const volatile unsigned char *)&frame.sprite_flags)[0]);
    ecx(height << 2);
    return (from_al() & 0x80) != 0;
}

void apply_clip_wall_sprite_z_offset(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword entry = eax(from_eax());
    Dword z, offset;
    entry = eax((long)entry >> 16);
    eax(entry & 255);
    offset = edx((signed char)from_al());
    eax(0);
    al(sprite->y_repeat);
    offset = eax(from_eax() * offset);
    z = edx(frame.sprite_z);
    offset = eax(offset << 2);
    frame.sprite_z = edx(z - offset);
}

int clip_wall_sprite_is_too_high(void)
{
    volatile ClipLinesFrame frame;
    Dword top = eax(frame.sprite_z);
    Dword clearance = edx(frame.ceiling_clearance);
    Dword bottom = ebx(frame.sprite_z);
    top = eax(top - from_ecx());
    bottom = ebx(bottom + clearance);
    ecx(frame.floor_clearance);
    edx(frame.z);
    frame.sprite_z = bottom;
    eax(top - from_ecx());
    return (long)from_edx() >= (long)bottom;
}

int clip_wall_sprite_is_too_low(void)
{
    return (long)from_eax() >= (long)from_edx();
}

int clip_wall_sprite_has_flipped_x_offset(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword tile = ebx(sprite->tile);
    Dword animation = eax(range_tile_animation[tile]);
    Dword offset, bias, flags;
    animation = eax((long)animation >> 8);
    eax(animation & 255);
    offset = edx((signed char)from_al());
    bias = eax(sprite->x_offset);
    eax(bias + offset);
    flags = edx(frame.sprite_flags);
    return (long)edx(flags & 4) > 0;
}

void flip_clip_wall_sprite_offset(void)
{
    eax(0UL - from_eax());
}

void clip_wall_sprite_x_axis(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword angle = ecx(sprite->angle);
    Dword index = edx(angle);
    Dword repeat, axis;
    index = edx(index & 2047);
    repeat = esi(sprite->x_repeat);
    axis = edx(range_sine[index]);
    frame.axis_x = edx(axis * repeat);
}

void clip_wall_sprite_y_axis(void)
{
    Dword angle = edx(from_ecx() + 0x600);
    Dword axis;
    angle = edx(angle & 2047);
    axis = edx(range_sine[angle]);
    edx(axis * from_esi());
}

void prepare_clip_wall_sprite_width(void)
{
    volatile ClipLinesFrame frame;
    Dword width = esi(range_tile_width[from_ebx()]);
    Dword offset = ecx(width);
    offset = ecx((long)offset >> 1);
    offset = ecx(offset + from_eax());
    eax(frame.axis_x);
    ebx(offset);
    frame.axis_y = from_edx();
}

void clip_wall_sprite_first_x(void)
{
    volatile ClipLinesFrame frame;
    Dword x = edx(frame.start_x);
    ebx(from_esi());
    x = edx(x - from_eax());
    eax(frame.axis_x);
    frame.start_x = x;
}

void clip_wall_sprite_second_x(void)
{
    volatile ClipLinesFrame frame;
    Dword x = edx(frame.start_x);
    ebx(from_ecx());
    x = edx(x + from_eax());
    eax(frame.axis_y);
    frame.end_x = x;
}

void clip_wall_sprite_first_y(void)
{
    volatile ClipLinesFrame frame;
    Dword y = ebx(frame.start_y);
    ecx(frame.radius);
    y = ebx(y - from_eax());
    eax(frame.axis_y);
    frame.start_y = y;
    ebx(from_esi());
    edi(frame.end_x);
}

#pragma aux clip_wall_sprite_tile_width value [esi];
Dword clip_wall_sprite_tile_width(void)
{
    return range_tile_width[from_ebx()];
}

extern int clipinsideboxline(Dword center_x, Dword center_y, Dword start_x, Dword start_y,
                             Dword end_x, Dword end_y, Dword radius);
#pragma aux clipinsideboxline parm [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx];

int test_clip_wall_sprite_segment(void)
{
    volatile ClipLinesFrame frame;
    Dword end_y = edx(frame.start_y);
    Dword radius = from_ecx();
    end_y = edx(end_y + from_eax());
    frame.end_y = end_y;
    return clipinsideboxline(eax(frame.mid_x), edx(frame.mid_y), ebx(frame.start_x),
                            ecx(frame.start_y), from_edi(), end_y, radius) != 0;
}

/* The original call interleaves argument pushes and reads from its caller's frame. */
void load_clip_wall_sprite_last_y_base(void)
{
    volatile ClipLinesFrame frame;
    edx(frame.start_y);
}

void stage_clip_wall_sprite_end_y_and_start_x(void)
{
    struct {
        Dword radius;
        ClipLinesFrame frame;
    } volatile args;
    edx(from_edx() + from_eax());
    ebx(args.frame.start_x);
}

void stage_clip_wall_sprite_start_y_and_mid_x(void)
{
    struct {
        Dword arguments[2];
        ClipLinesFrame frame;
    } volatile args;
    ecx(args.frame.start_y);
    eax(args.frame.mid_x);
}

void save_clip_wall_sprite_end_y_and_stage_mid_y(void)
{
    struct {
        Dword arguments[3];
        ClipLinesFrame frame;
    } volatile args;
    args.frame.end_y = from_edx();
    edx(args.frame.mid_y);
}
