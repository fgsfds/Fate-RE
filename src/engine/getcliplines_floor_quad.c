/* Project the floor sprite collision quad and calculate its clipping offsets.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SectorWord;
typedef struct {
    Dword z, y, x;
    Dword y_repeat, sine, cosine, tile_height, tile_width;
    Dword y_basis, x_basis, sprite_z;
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




extern volatile Dword clip_quad_x[4], clip_quad_y[4];
extern const volatile short range_sine[];
extern const volatile short nextspritesect[], clipsectnum;
extern Dword from_edx(void);
extern short ax(short);
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];

void finish_floor_clip_first_x(void)
{
    volatile ClipLinesFrame frame;
    Dword x = edx(frame.start_x);
    Dword cosine = esi(frame.cosine);
    edi(frame.x_basis);
    ebx(frame.y_basis);
    esi(0UL - cosine);
    x = edx(x + from_eax());
    eax(frame.sine);
    clip_quad_x[0] = x;
}

void finish_floor_clip_first_y(void)
{
    volatile ClipLinesFrame frame;
    Dword span = ebx(frame.tile_width);
    Dword y;
    ebx(span * from_ecx());
    y = edx(frame.start_y);
    y = edx(y + from_eax());
    eax(frame.sine);
    clip_quad_y[0] = y;
}

void finish_floor_clip_second_x(void)
{
    volatile ClipLinesFrame frame;
    Dword x = edx(clip_quad_x[0]);
    edi(frame.y_repeat);
    x = edx(x - from_eax());
    eax(frame.cosine);
    clip_quad_x[1] = x;
}

void finish_floor_clip_second_y(void)
{
    volatile ClipLinesFrame frame;
    Dword height = ebx(frame.tile_height);
    Dword y;
    ebx(height * from_edi());
    y = edx(clip_quad_y[0]);
    clip_quad_y[1] = eax(from_eax() + y);
    eax(frame.cosine);
}

void finish_floor_clip_remaining_x(void)
{
    volatile ClipLinesFrame frame;
    Dword shift = ecx(from_eax());
    Dword x = eax(clip_quad_x[1]);
    shift = ecx(0UL - shift);
    clip_quad_x[2] = eax(x + shift);
    x = eax(clip_quad_x[0]);
    shift = ecx(shift + x);
    eax(frame.sine);
    clip_quad_x[3] = shift;
}

void finish_floor_clip_remaining_y(void)
{
    Dword shift = ecx(from_eax());
    Dword y = eax(clip_quad_y[1]);
    shift = ecx(0UL - shift);
    clip_quad_y[2] = eax(y + shift);
    y = eax(clip_quad_y[0]);
    clip_quad_y[3] = ecx(shift + y);
}

void load_floor_clip_first_offset_sine(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword angle = eax(sprite->angle);
    short sine;
    angle = eax((angle + 0x100) & 2047);
    sine = ax(range_sine[angle]);
    ebx(frame.wall_distance);
    eax(sine);
}

void load_floor_clip_second_offset_sine(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword angle;
    short sine;
    frame.x_basis = from_eax();
    angle = eax(sprite->angle);
    angle = eax((angle - 0x100) & 2047);
    sine = ax(range_sine[angle]);
    eax(sine);
}

#pragma aux load_floor_clip_origin_y value [ebp];
Dword load_floor_clip_origin_y(void)
{
    volatile ClipLinesFrame frame;
    return frame.y;
}

int floor_clip_edge_01_faces_origin(void)
{
    volatile ClipLinesFrame frame;
    Dword origin = ebx(frame.x);
    Dword y = edx(clip_quad_y[1]);
    Dword x, a, b;
    frame.y_basis = from_eax();
    x = eax(clip_quad_x[0]);
    y = edx(y - from_ebp());
    x = eax(x - origin);
    a = edx(y * x);
    x = eax(clip_quad_x[1]);
    x = eax(x - origin);
    y = ebx(clip_quad_y[0]);
    y = ebx(y - from_ebp());
    b = eax(x * y);
    return (long)a < (long)b;
}

void follow_clip_sector_sprite_link(void)
{
    volatile ClipLinesFrame frame;
    Dword index = eax(frame.wall_index.value);
    eax(nextspritesect[index]);
}

int clip_sector_has_another_sprite(void)
{
    volatile ClipLinesFrame frame;
    frame.wall_index.value = from_eax();
    return (long)ebx(frame.wall_index.value) >= 0;
}

void advance_clip_sprite_sector(void)
{
    volatile ClipLinesFrame frame;
    ++frame.pending_sector;
}

int clip_have_more_sprite_sectors(void)
{
    volatile ClipLinesFrame frame;
    Dword cursor = edx(frame.pending_sector);
    Dword count = eax(clipsectnum);
    return (long)count > (long)cursor;
}
