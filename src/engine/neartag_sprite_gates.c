/* Walk the sector walls and select tagged sprites that intersect the ray height.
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

extern const volatile NearTagSprite near_tag_sprites[];
extern const volatile short sector_sprite_head[], range_tile_height[];
extern short from_cx(void), from_bx(void), dx(short), from_dx(void);
extern Dword from_edx(void);
extern unsigned char al(unsigned char), from_al(void), bl(unsigned char);
extern unsigned char dl(unsigned char), from_dl(void), dh(unsigned char);
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux from_bx = "" value [bx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];

void advance_near_tag_wall_index(void)
{
    volatile NearTagFrame frame;
    Dword index = ecx(frame.wall_index);
    ecx(index + 1);
}

#pragma aux advance_near_tag_wall_pointer value [ebp];
Dword advance_near_tag_wall_pointer(void)
{
    return from_ebp() + 32;
}

void publish_near_tag_wall_index(void)
{
    volatile NearTagFrame frame;
    frame.wall_index = from_ecx();
}

int near_tag_has_another_wall(void)
{
    volatile NearTagFrame frame;
    Dword last = eax(frame.last_wall.words.low);
    return (long)last >= (long)frame.wall_index;
}

void near_tag_first_sprite(void)
{
    volatile NearTagFrame frame;
    Dword sector = eax(frame.sector_index.words.low);
    eax(sector_sprite_head[sector]);
}

void near_tag_sprite_slot(void)
{
    esi(from_esi() * sizeof(NearTagSprite));
}

void near_tag_low_sprite_tag_mode(void)
{
    volatile NearTagFrame frame;
    ebx(0);
    al(frame.tag_mode);
    frame.tag_flags.words.low = from_bx();
    al(from_al() & 1);
}

int near_tag_sprite_address(void)
{
    esi(from_esi() + (Dword)near_tag_sprites);
    return eax(from_eax() & 255) != 0;
}

int near_tag_sprite_has_low_tag(void)
{
    const volatile NearTagSprite *sprite = (const volatile NearTagSprite *)from_esi();
    return sprite->low_tag != 0;
}

int near_tag_sprite_has_high_tag(void)
{
    const volatile NearTagSprite *sprite = (const volatile NearTagSprite *)from_esi();
    return sprite->high_tag != 0;
}

void mark_near_tag_sprite_low(void)
{
    volatile NearTagFrame frame;
    frame.tag_flags.words.low = 1;
}

void mark_near_tag_sprite_high(void)
{
    volatile NearTagFrame frame;
    ((volatile unsigned char *)&frame.tag_flags.value)[0] |= 1;
}

int near_tag_sprite_matches_tag_mode(void)
{
    volatile NearTagFrame frame;
    return frame.tag_flags.words.low != 0;
}

void load_near_tag_sprite_position(void)
{
    volatile NearTagFrame frame;
    const volatile NearTagSprite *sprite = (const volatile NearTagSprite *)from_esi();
    frame.wall_start_x = eax(sprite->x);
    frame.wall_start_y = eax(sprite->y);
    eax(sprite->z);
}

#pragma aux load_near_tag_sprite_origin_x value [ebp];
Dword load_near_tag_sprite_origin_x(void)
{
    volatile NearTagFrame frame;
    return frame.start_x;
}

int near_tag_sprite_is_in_front(void)
{
    volatile NearTagFrame frame;
    Dword x, y, delta, origin;
    frame.sprite_z = from_eax();
    x = eax(frame.wall_start_x);
    delta = edx(frame.ray_x_delta);
    x = eax(x - from_ebp());
    x = eax(x * delta);
    origin = ebx(frame.start_y);
    y = edx(frame.wall_start_y);
    delta = ecx(frame.ray_y_delta);
    y = edx(y - origin);
    y = edx(y * delta);
    return (long)edi(x + y) > 0;
}

void near_tag_square_ray_x(void)
{
    volatile NearTagFrame frame;
    Dword x = eax(frame.ray_x_delta);
    eax(x * from_eax());
}

#pragma aux near_tag_ray_norm_y value [ebp];
Dword near_tag_ray_norm_y(void)
{
    return from_ecx();
}

#pragma aux near_tag_square_ray_y value [ebp];
Dword near_tag_square_ray_y(void)
{
    return from_ebp() * from_ecx();
}

#pragma aux near_tag_sum_ray_squared value [ebp];
Dword near_tag_sum_ray_squared(void)
{
    return from_ebp() + from_eax();
}

void near_tag_sprite_z_projection_inputs(void)
{
    volatile NearTagFrame frame;
    eax(frame.ray_delta_z);
    ecx(from_ebp());
    ebx(from_edi());
}

void near_tag_store_projected_z(void)
{
    volatile NearTagFrame frame;
    Dword z = edx(frame.start_z);
    frame.hit_z = edx(z + from_eax());
}

void near_tag_sprite_tile(void)
{
    const volatile NearTagSprite *sprite = (const volatile NearTagSprite *)from_esi();
    eax(sprite->tile);
}

#pragma aux near_tag_sprite_tile_height value [edx];
Dword near_tag_sprite_tile_height(void)
{
    return range_tile_height[from_eax()];
}

int near_tag_sprite_centered(void)
{
    const volatile NearTagSprite *sprite = (const volatile NearTagSprite *)from_esi();
    eax(0);
    al(sprite->y_repeat);
    eax(from_eax() * from_edx());
    dx(sprite->flags);
    dh(0);
    dl(from_dl() & 0x80);
    return edx(from_dx()) != 0;
}

void center_near_tag_sprite_height(void)
{
    volatile NearTagFrame frame;
    Dword z = ebx(frame.sprite_z);
    Dword half = edx(from_eax() * 2);
    frame.sprite_z = ebx(z + half);
}

void near_tag_sprite_animation_offset(void)
{
    const volatile NearTagSprite *sprite = (const volatile NearTagSprite *)from_esi();
    Dword tile = edx(sprite->tile);
    edx(tile * 4);
}

void offset_near_tag_sprite_height(void)
{
    volatile NearTagFrame frame;
    const volatile NearTagSprite *sprite = (const volatile NearTagSprite *)from_esi();
    Dword offset = from_edx();
    Dword z;
    offset = edx((long)offset >> 16);
    ebx(0);
    edx(offset & 255);
    bl(sprite->y_repeat);
    offset = edx((signed char)from_dl());
    offset = edx(offset * from_ebx());
    z = ecx(frame.sprite_z);
    offset = edx(offset << 2);
    frame.sprite_z = ecx(z - offset);
}

int near_tag_sprite_ray_below_bottom(void)
{
    volatile NearTagFrame frame;
    Dword z = edx(frame.hit_z);
    Dword bottom = ebx(frame.sprite_z);
    return (long)z > (long)bottom;
}

int near_tag_sprite_ray_above_top(void)
{
    volatile NearTagFrame frame;
    Dword height = eax(from_eax() << 2);
    Dword bottom = edx(from_ebx());
    Dword z = ecx(frame.hit_z);
    return (long)edx(bottom - height) > (long)z;
}
