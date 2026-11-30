/* Test lateral sprite distance, publish a closer hit, and advance the traversal.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} TagWord;
typedef struct {
    Dword hit_z, hit_y, hit_x;
    Dword ray_y_delta, wall_start_x;
    Dword lateral_x, sprite_z;
    Dword ray_delta_z, start_z, wall_index, start_y, ray_end_z, ray_end_y, ray_end_x;
    Dword wall_start_y, ray_x_delta, start_x;
    TagWord sector_count;
    TagWord last_wall;
    TagWord sector_cursor;
    TagWord tag_flags, sector_index, next_sector;
    unsigned char before_direction[0x10];
    short direction, direction_padding;
    volatile short *tagged_sector, *tagged_wall, *tagged_sprite;
    volatile long *tagged_distance;
    Dword max_distance;
    unsigned char tag_mode;
} NearTagFrame;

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
    unsigned char before_repeat[4];
    unsigned char x_repeat, y_repeat;
    unsigned char before_tags[16];
    short low_tag, high_tag, after_tags;
} NearTagSprite;


extern const volatile short range_tile_width[], range_sine[], nextspritesect[];
extern Dword from_edx(void);
extern unsigned char al(unsigned char);
extern short si(short), from_si(void), dx(short), from_dx(void);
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux si = "" parm [si] value [si] modify exact [];
#pragma aux from_si = "" value [si] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];

void near_tag_lateral_projection_inputs(void)
{
    volatile NearTagFrame frame;
    Dword y = eax(frame.wall_start_y);
    Dword origin_y = edx(frame.start_y);
    Dword ray_x = ebx(frame.ray_x_delta);
    Dword origin_x, x;
    y = eax(y - origin_y);
    y = eax(y * ray_x);
    origin_x = ecx(frame.start_x);
    x = edx(frame.wall_start_x);
    x = edx(x - origin_x);
    x = edx(x * frame.ray_y_delta);
    y = eax(y - x);
    ecx(from_ebp());
    ebx(y);
    eax(frame.ray_x_delta);
}

void near_tag_store_lateral_x(void)
{
    volatile NearTagFrame frame;
    frame.lateral_x = from_eax();
    eax(frame.ray_y_delta);
}

void near_tag_lateral_radius_inputs(void)
{
    volatile NearTagFrame frame;
    const volatile NearTagSprite *sprite = (const volatile NearTagSprite *)from_esi();
    Dword y = eax(from_eax() * from_eax());
    Dword x = ebx(frame.lateral_x);
    x = ebx(x * from_ebx());
    ebx(x + y);
    eax(sprite->tile);
}

#pragma aux near_tag_sprite_tile_width value [edx];
Dword near_tag_sprite_tile_width(void)
{
    return range_tile_width[from_eax()];
}

int near_tag_sprite_outside_radius(void)
{
    const volatile NearTagSprite *sprite = (const volatile NearTagSprite *)from_esi();
    Dword width;
    eax(0);
    al(sprite->x_repeat);
    width = eax(from_eax() * from_edx());
    width = eax(width * from_eax());
    width = eax((long)width >> 7);
    return (long)from_ebx() > (long)width;
}

void near_tag_sprite_hit_projection_inputs(void)
{
    volatile NearTagFrame frame;
    eax(frame.ray_x_delta);
    ebx(from_edi());
}

void near_tag_store_sprite_hit_x(void)
{
    volatile NearTagFrame frame;
    Dword x = edx(frame.start_x);
    x = edx(x + from_eax());
    eax(frame.ray_y_delta);
    frame.hit_x = x;
}

int near_tag_sprite_hit_is_left_of_origin(void)
{
    volatile NearTagFrame frame;
    Dword y = edx(frame.start_y);
    Dword origin_x = esi(frame.start_x);
    Dword x;
    y = edx(y + from_eax());
    x = eax(frame.hit_x);
    edi(frame.start_y);
    x = eax(x - origin_x);
    frame.hit_y = y;
    return (long)x < 0;
}

void near_tag_make_axis_distance_positive(void)
{
    eax(0UL - from_eax());
}

int near_tag_sprite_hit_is_above_origin(void)
{
    volatile NearTagFrame frame;
    edx(from_eax());
    return (long)eax(eax(frame.hit_y) - from_edi()) < 0;
}

int near_tag_ray_end_is_left_of_origin(void)
{
    volatile NearTagFrame frame;
    ebx(from_edx() + from_eax());
    return (long)eax(eax(frame.ray_end_x) - from_esi()) < 0;
}

int near_tag_ray_end_is_above_origin(void)
{
    volatile NearTagFrame frame;
    edx(from_eax());
    return (long)eax(eax(frame.ray_end_y) - from_edi()) < 0;
}

int near_tag_sprite_hit_is_farther(void)
{
    Dword distance = eax(from_eax() + from_edx());
    return (long)from_ebx() >= (long)distance;
}

void publish_near_tag_sprite_hit(void)
{
    volatile NearTagFrame frame;
    volatile short *out = (volatile short *)edx((Dword)frame.tagged_sprite);
    eax(frame.wall_index);
    *out = from_ax();
}

void prepare_near_tag_sprite_hit_angle(void)
{
    volatile NearTagFrame frame;
    Dword angle = edx(frame.direction);
    Dword phase = eax(angle + 0x800);
    eax(phase & 2047);
    ebx(frame.start_x);
}

#pragma aux load_near_tag_sprite_hit_y value [ebp];
Dword load_near_tag_sprite_hit_y(void)
{
    volatile NearTagFrame frame;
    return frame.hit_y;
}

void prepare_near_tag_sprite_hit_sine(void)
{
    si(range_sine[from_eax()]);
    eax(from_edx() + 0xa00);
}

#pragma aux subtract_near_tag_sprite_origin_y value [ebp];
Dword subtract_near_tag_sprite_origin_y(void)
{
    return from_ebp() - from_edi();
}

void prepare_near_tag_sprite_distance_inputs(void)
{
    volatile NearTagFrame frame;
    Dword phase = eax(from_eax() & 2047);
    edi(from_si());
    dx(range_sine[phase]);
    eax(frame.hit_x);
    esi(from_ebp());
    eax(from_eax() - from_ebx());
    ebx(from_dx());
}

void follow_near_tag_sprite_link(void)
{
    volatile NearTagFrame frame;
    Dword index = eax(frame.wall_index);
    eax(nextspritesect[index]);
}

int near_tag_has_next_sprite(void)
{
    volatile NearTagFrame frame;
    frame.wall_index = from_eax();
    return (long)esi(frame.wall_index) >= 0;
}

int near_tag_has_more_sectors(void)
{
    volatile NearTagFrame frame;
    Dword cursor = eax(frame.sector_cursor.value);
    cursor = eax(cursor + 1);
    edx(frame.sector_count.value);
    frame.sector_cursor.value = cursor;
    return from_ax() < from_dx();
}

int finish_near_tag_search(void)
{
    return 0;
}
