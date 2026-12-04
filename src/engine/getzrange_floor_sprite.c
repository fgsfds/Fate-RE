/* Prepare the offsets and axes of a floor-aligned collision sprite.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef struct {
    long x, y, z;
    short flags, tile;
    signed char shade;
    unsigned char palette, clip_distance, filler, x_repeat, y_repeat;
    signed char x_offset, y_offset;
    unsigned char before_angle[4];
    short angle;
    unsigned char remaining[14];
} RangeSprite;
typedef struct {
    Dword z, y, x;
    Dword y_repeat, x_repeat, height, width, sine, cosine, angle;
    Dword min_sprite_z, max_sprite_z;
    unsigned char before_x_basis[0xc];
    Dword x_basis, animation_byte;
    unsigned char before_y_basis[0x28];
    Dword y_basis;
    Dword sprite_x, limit, sector_cursor;
    Dword sprite_flags;
    unsigned char before_overlap[4];
    unsigned char overlap;
    unsigned char before_distance[0x23];
    Dword distance;
    unsigned char clip_mode;
} RangeSpriteFrame;

extern const volatile RangeSprite range_sprites[];
extern const volatile short range_clip_sectors[], sector_sprite_head[], range_tile_height[];
extern const volatile Dword range_tile_animation[];

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern unsigned char al(unsigned char), ah(unsigned char), bh(unsigned char), bl(unsigned char);
extern unsigned char dh(unsigned char), dl(unsigned char), read_al(void), read_ah(void), read_bl(void), read_dh(void);
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux bh = "" parm [bh] value [bh] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux read_al = "" value [al] modify exact [];
#pragma aux read_ah = "" value [ah] modify exact [];
#pragma aux read_bl = "" value [bl] modify exact [];
#pragma aux read_dh = "" value [dh] modify exact [];
extern short ax(short), read_ax(void), read_bx(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux read_ax = "" value [ax] modify exact [];
#pragma aux read_bx = "" value [bx] modify exact [];
extern void sprite_frame(volatile RangeSpriteFrame *);
#pragma aux sprite_frame = "" parm [edi] modify exact [];

extern const volatile short range_sine[], range_tile_width[];
extern Dword from_esi(void), from_edi(void);
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern unsigned char read_dl(void);
#pragma aux read_dl = "" value [dl] modify exact [];
extern short read_si(void);
#pragma aux read_si = "" value [si] modify exact [];

int range_floor_sprite_one_sided(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword z;
    sprite_frame(&frame);
    z = eax(sprite->z);
    frame.max_sprite_z = z;
    frame.min_sprite_z = z;
    eax(frame.sprite_flags);
    ah(0);
    al(read_al() & 64);
    return eax(read_ax()) != 0;
}

int range_blocks_floor_sprite_side(void)
{
    volatile RangeSpriteFrame frame;
    Dword reversed, front, plane, query;
    sprite_frame(&frame);
    eax(frame.sprite_flags);
    ah(0);
    al(read_al() & 8);
    reversed = eax(read_ax());
    al(reversed == 0);
    plane = edi(frame.max_sprite_z);
    front = edx(from_eax());
    query = eax(frame.z);
    front = edx(front & 255);
    al((long)query > (long)plane);
    return eax(from_eax() & 255) == front;
}

void range_floor_sprite_offsets(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword tile, x, y, offset;
    sprite_frame(&frame);
    tile = ebx(sprite->tile);
    x = eax(range_tile_animation[tile]);
    x = eax((long)x >> 8);
    y = edx(range_tile_animation[tile]);
    x = eax(x & 255);
    y = edx((long)y >> 16);
    frame.animation_byte = x;
    y = edx(y & 255);
    al((unsigned char)frame.animation_byte);
    frame.animation_byte = y;
    offset = esi((signed char)read_al());
    x = eax(sprite->x_offset);
    dl((unsigned char)frame.animation_byte);
    eax(x + offset);
    offset = esi((signed char)read_dl());
    y = edx(sprite->y_offset);
    edx(y + offset);
}

#define RANGE_FLOOR_FLIP(name, mask, pin, value) \
void name(void) \
{ \
    volatile RangeSpriteFrame frame; \
    Dword flags; \
    sprite_frame(&frame); \
    flags = esi(frame.sprite_flags); \
    esi(flags & mask); \
    if ((long)esi(read_si()) > 0) \
        pin(0UL - value()); \
}
RANGE_FLOOR_FLIP(flip_range_floor_sprite_x, 4, eax, from_eax)
RANGE_FLOOR_FLIP(flip_range_floor_sprite_y, 8, edx, from_edx)

void range_floor_sprite_axes(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword angle, index;
    sprite_frame(&frame);
    angle = esi(sprite->angle);
    frame.angle = angle;
    index = esi(angle + 512);
    index = esi(index & 2047);
    frame.cosine = esi(range_sine[index]);
    index = esi(frame.angle);
    frame.sine = esi(range_sine[index]);
}

void range_floor_sprite_dimensions(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword tile, width, height;
    sprite_frame(&frame);
    tile = from_ebx();
    width = esi(range_tile_width[tile]);
    height = ebx(range_tile_height[tile]);
    frame.height = height;
    ebx(0);
    bl(sprite->y_repeat);
    frame.width = width;
    frame.y_repeat = from_ebx();
}

void range_floor_sprite_first_corner(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword width, height, x, y, repeat_x, repeat_y, sin;
    sprite_frame(&frame);
    width = ebx(frame.width);
    width = ebx((long)width >> 1);
    repeat_x = esi(sprite->x_repeat);
    x = eax(from_eax() + width);
    width = ebx(repeat_x);
    width = ebx(width * x);
    height = eax(frame.height);
    height = eax((long)height >> 1);
    y = eax(height + from_edx());
    repeat_y = edx(frame.y_repeat);
    height = edx(repeat_y * y);
    frame.x_repeat = repeat_x;
    esi(frame.cosine);
    frame.x_basis = width;
    sin = eax(frame.sine);
    edi(height);
    frame.y_basis = height;
    eax(sin);
}
