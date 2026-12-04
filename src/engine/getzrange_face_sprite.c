/* Select collision sprites and compute a face sprite's vertical bounds.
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
    unsigned char before_min_sprite_z[0x1c];
    Dword min_sprite_z, max_sprite_z;
    unsigned char before_sprite_x[0x40];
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

void begin_range_sprite_sectors(void)
{
    volatile RangeSpriteFrame frame;
    sprite_frame(&frame);
    frame.sector_cursor = esi(0);
}

void first_range_sector_sprite(void)
{
    Dword sector = eax(range_clip_sectors[from_edx()]);
    eax(sector_sprite_head[sector]);
}

#pragma aux range_sprite_offset parm [ebx] value [ebp];
Dword range_sprite_offset(Dword index)
{
    return index * sizeof(RangeSprite);
}

#pragma aux range_sprite_address value [ebp];
const volatile RangeSprite *range_sprite_address(void)
{
    return (const volatile RangeSprite *)(from_ebp() + (Dword)range_sprites);
}

int range_sprite_clip_is_default(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    unsigned char mode;
    sprite_frame(&frame);
    ax(sprite->flags);
    mode = dl(frame.clip_mode);
    frame.sprite_flags = from_eax();
    return mode == 0;
}

int range_default_sprite_is_blocking(void)
{
    ah(0);
    al(read_al() & 1);
    return eax(read_ax()) != 0;
}

int range_projectile_sprite_is_blocking(void)
{
    volatile RangeSpriteFrame frame;
    sprite_frame(&frame);
    eax(frame.sprite_flags);
    al(0);
    ah(read_ah() & 1);
    return eax(read_ax()) != 0;
}

int read_range_sprite_alignment(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword x;
    sprite_frame(&frame);
    ebx(frame.sprite_flags);
    x = eax(sprite->x);
    ecx(sprite->y);
    dh(0);
    bh(0);
    frame.sprite_x = x;
    bl(read_bl() & 0x30);
    frame.overlap = read_dh();
    return (unsigned short)read_bx() < 16;
}

int range_sprite_is_face_aligned(void)
{
    return read_bx() == 0;
}

int range_face_sprite_x_inside(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword radius, distance, x, query_x;
    sprite_frame(&frame);
    eax(0);
    al(sprite->clip_distance);
    distance = esi(frame.distance);
    radius = eax(from_eax() * 4UL);
    radius = eax(radius + distance);
    radius = eax(radius + 1);
    query_x = edi(frame.x);
    frame.limit = radius;
    x = eax(frame.sprite_x);
    x = eax(x - query_x);
    radius = edx(frame.limit);
    if ((long)x < 0)
        x = eax(0UL - x);
    return (long)x <= (long)radius;
}

int range_face_sprite_y_inside(void)
{
    volatile RangeSpriteFrame frame;
    Dword y, query;
    sprite_frame(&frame);
    query = ebx(frame.y);
    y = eax(from_ecx());
    y = eax(y - query);
    if ((long)y < 0)
        y = eax(0UL - y);
    return (long)y <= (long)from_edx();
}

int prepare_range_sprite_height(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword tile, height;
    sprite_frame(&frame);
    frame.max_sprite_z = eax(sprite->z);
    tile = eax(sprite->tile);
    height = edx(range_tile_height[tile]);
    eax(0);
    al(sprite->y_repeat);
    height = eax(from_eax() * height);
    frame.limit = eax(height * 2UL);
    eax(frame.sprite_flags);
    ah(0);
    al(read_al() & 128);
    return eax(read_ax()) != 0;
}

void center_range_sprite_height(void)
{
    volatile RangeSpriteFrame frame;
    Dword height;
    sprite_frame(&frame);
    height = eax(frame.limit);
    frame.max_sprite_z += height;
}

int range_tile_has_vertical_offset(void)
{
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword tile = eax(sprite->tile);
    Dword offset = eax(tile * 4UL);
    return (*(const volatile unsigned char *)((const volatile unsigned char *)range_tile_animation + offset + 2) & 255) != 0;
}

void apply_range_tile_vertical_offset(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword index, offset, repeat, bottom;
    sprite_frame(&frame);
    index = from_eax();
    offset = eax(*(const volatile Dword *)((const volatile unsigned char *)range_tile_animation + index));
    offset = eax((long)offset >> 16);
    edx(0);
    eax(offset & 255);
    dl(sprite->y_repeat);
    offset = eax((signed char)read_al());
    repeat = from_edx();
    offset = eax(offset * repeat);
    bottom = edi(frame.max_sprite_z);
    offset = eax(offset * 4UL);
    frame.max_sprite_z = edi(bottom - offset);
}

void publish_range_sprite_bounds(void)
{
    volatile RangeSpriteFrame frame;
    Dword height, bottom;
    sprite_frame(&frame);
    height = eax(frame.limit);
    bottom = edx(frame.max_sprite_z);
    height = eax(height * 2UL);
    frame.min_sprite_z = edx(bottom - height);
    frame.overlap = 1;
}

int range_face_delta_inside(void)
{
    return (long)from_eax() <= (long)from_edx();
}
