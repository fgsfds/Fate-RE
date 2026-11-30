/* Emit the facing side and endpoint cap of a blocking wall sprite.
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
    Dword side_offset, across_offset, sprite_z;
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



extern const volatile short range_sine[];
extern Dword from_edx(void);
extern short ax(short);
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];

void load_clip_sprite_across_sine(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword angle = eax(sprite->angle);
    short sine;
    angle = eax((angle + 0x300) & 2047);
    sine = ax(range_sine[angle]);
    ebx(frame.wall_distance);
    eax(sine);
}

void load_clip_sprite_side_sine(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword angle;
    short sine;
    frame.across_offset = from_eax();
    angle = eax(sprite->angle);
    angle = eax((angle + 0x100) & 2047);
    sine = ax(range_sine[angle]);
    ecx(frame.y);
    eax(sine);
}

#pragma aux load_clip_sprite_origin_x value [ebp];
Dword load_clip_sprite_origin_x(void)
{
    volatile ClipLinesFrame frame;
    return frame.x;
}

void load_clip_sprite_first_cross_operands(void)
{
    volatile ClipLinesFrame frame;
    Dword x = ebx(frame.start_x);
    Dword y = edx(frame.end_y);
    ebx(x - from_ebp());
    edx(y - from_ecx());
}

void dot_clip_sprite_first_cross(void)
{
    Dword x = ecx(from_ebx());
    ecx(x * from_edx());
}

int clip_wall_sprite_front_faces_origin(void)
{
    volatile ClipLinesFrame frame;
    Dword second_x, first_y, second_cross, y;
    second_x = ebx(from_edi());
    y = edi(frame.y);
    first_y = edx(frame.start_y);
    second_x = ebx(second_x - from_ebp());
    first_y = edx(first_y - y);
    second_cross = edx(first_y * second_x);
    frame.side_offset = from_eax();
    return (long)from_ecx() >= (long)second_cross;
}

void prepare_front_clip_sprite_line(void)
{
    volatile ClipLinesFrame frame;
    edx(frame.wall_index.words.low);
    ecx(frame.end_y);
    edi(frame.across_offset);
    edx(from_edx() + 0xc000);
    ebx(frame.end_x);
}

typedef struct {
    Dword pushed_tag;
    ClipLinesFrame frame;
} SpriteLineArguments;

void offset_front_clip_sprite_line(void)
{
    volatile SpriteLineArguments args;
    Dword side = from_eax();
    edx(args.frame.start_y);
    ebx(from_ebx() + side);
    edx(from_edx() + side);
    eax(args.frame.start_x);
    ecx(from_ecx() - from_edi());
    eax(from_eax() + from_edi());
}

long clip_back_wall_sprite_flags_or_skip(void)
{
    volatile ClipLinesFrame frame;
    return (((const volatile unsigned char *)&frame.sprite_flags)[0] & 0x40) ?
        -1 : (long)frame.sprite_flags;
}

void prepare_back_clip_sprite_tag(void)
{
    volatile ClipLinesFrame frame;
    edx(frame.wall_index.words.low);
    ecx(frame.start_y);
}

#pragma aux load_clip_sprite_across_offset value [ebp];
Dword load_clip_sprite_across_offset(void)
{
    volatile ClipLinesFrame frame;
    return frame.across_offset;
}

void prepare_back_clip_sprite_line(void)
{
    volatile ClipLinesFrame frame;
    edx(from_edx() + 0xc000);
    ebx(frame.start_x);
}

void offset_back_clip_sprite_line(void)
{
    volatile SpriteLineArguments args;
    Dword side = from_eax();
    edx(args.frame.end_y);
    ebx(from_ebx() - side);
    edx(from_edx() - side);
    eax(args.frame.end_x);
    ecx(from_ecx() + from_ebp());
    eax(from_eax() - from_ebp());
}

int clip_wall_sprite_needs_start_cap(void)
{
    volatile ClipLinesFrame frame;
    Dword normal, x, y, origin_y, projected_x, projected_y;
    normal = edx(frame.end_x);
    x = eax(frame.start_x);
    ebx(frame.start_x);
    normal = edx(normal - x);
    x = eax(frame.x);
    x = eax(x - from_ebx());
    projected_x = edx(normal * x);
    y = ecx(frame.start_y);
    normal = ebx(frame.end_y);
    origin_y = eax(frame.y);
    normal = ebx(normal - y);
    origin_y = eax(origin_y - y);
    projected_y = eax(origin_y * normal);
    return (long)eax(projected_y + projected_x) < 0;
}

void prepare_clip_sprite_start_cap(void)
{
    volatile ClipLinesFrame frame;
    eax(frame.wall_index.words.low);
    edi(frame.side_offset);
    ebx(frame.start_x);
}

void offset_clip_sprite_start_cap(void)
{
    volatile ClipLinesFrame frame;
    edx(frame.start_y);
    eax(from_eax() + 0xc000);
    ecx(from_ecx() + from_edi());
    ebx(from_ebx() + from_ebp());
}

void finish_clip_sprite_start_cap(void)
{
    volatile SpriteLineArguments args;
    eax(args.frame.start_x);
    edx(from_edx() + from_ebp());
    eax(from_eax() - from_edi());
}

int clip_wall_sprite_needs_end_cap(void)
{
    volatile ClipLinesFrame frame;
    Dword normal, x, y, origin_y, projected_x, projected_y;
    normal = ebx(frame.start_x);
    x = edi(frame.end_x);
    y = eax(frame.x);
    normal = ebx(normal - x);
    y = eax(y - x);
    projected_x = ebx(normal * y);
    edx(from_ecx());
    y = eax(frame.end_y);
    origin_y = ecx(frame.end_y);
    normal = edx(from_edx() - y);
    y = eax(frame.y);
    y = eax(y - origin_y);
    projected_y = eax(y * normal);
    return (long)eax(projected_y + projected_x) < 0;
}

void prepare_clip_sprite_end_cap(void)
{
    volatile ClipLinesFrame frame;
    eax(frame.wall_index.words.low);
    esi(frame.side_offset);
    edx(frame.end_y);
    ebx(from_edi());
    edi(frame.across_offset);
    eax(from_eax() + 0xc000);
    ecx(from_ecx() - from_esi());
}

void finish_clip_sprite_end_cap(void)
{
    volatile SpriteLineArguments args;
    ebx(from_ebx() - from_edi());
    eax(args.frame.end_x);
    edx(from_edx() - from_edi());
    eax(from_eax() + from_esi());
}
