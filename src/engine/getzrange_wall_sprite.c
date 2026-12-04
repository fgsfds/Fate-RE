/* Compute a wall-aligned sprite's collision segment and vertical extent.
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
    Dword width_work;
    unsigned char before_basis_x[8];
    Dword basis_x;
    unsigned char before_basis_y[0x2c];
    Dword basis_y;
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
#pragma aux sprite_frame = "" parm [edx] modify exact [];

extern const volatile short range_sine[], range_tile_width[];
extern Dword from_esi(void), from_edi(void);
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern unsigned char read_dl(void), ch(unsigned char), read_ch(void);
#pragma aux read_dl = "" value [dl] modify exact [];
#pragma aux ch = "" parm [ch] value [ch] modify exact [];
#pragma aux read_ch = "" value [ch] modify exact [];
extern short read_dx(void);
#pragma aux read_dx = "" value [dx] modify exact [];

void range_wall_sprite_x_offset(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword tile, animation, offset, x;
    sprite_frame(&frame);
    tile = ebx(sprite->tile);
    animation = eax(range_tile_animation[tile]);
    animation = eax((long)animation >> 8);
    eax(animation & 255);
    offset = edx((signed char)read_al());
    x = eax(sprite->x_offset);
    x = eax(x + offset);
    edx(frame.sprite_flags);
    dh(0);
    dl(read_dl() & 4);
    if ((long)edx(read_dx()) > 0)
        eax(0UL - x);
}

void range_wall_sprite_axes(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword angle, repeat, axis, width, half, center;
    sprite_frame(&frame);
    frame.limit = edx(sprite->angle);
    edx(0);
    dl(sprite->x_repeat);
    frame.width_work = from_edx();
    angle = edx(frame.limit);
    angle = edx(angle & 2047u);
    repeat = esi(frame.width_work);
    axis = edx(range_sine[angle]);
    axis = esi(axis * repeat);
    angle = edx(frame.limit);
    angle = edx(angle + 1536u);
    angle = edx(angle & 2047u);
    frame.basis_x = axis;
    repeat = esi(frame.width_work);
    axis = edx(range_sine[angle]);
    esi(axis * repeat);
    width = edx(range_tile_width[from_ebx()]);
    frame.width_work = width;
    half = edx((long)width >> 1);
    edi(frame.sprite_x);
    center = edx(half + from_eax());
    eax(frame.basis_x);
    ebx(center);
    frame.limit = center;
}

void start_range_wall_sprite_x(void)
{
    volatile RangeSpriteFrame frame;
    Dword x;
    sprite_frame(&frame);
    ebx(frame.width_work);
    x = edi(from_edi() - from_eax());
    eax(frame.basis_x);
    frame.sprite_x = x;
}

void finish_range_wall_sprite_x(void)
{
    volatile RangeSpriteFrame frame;
    Dword x;
    sprite_frame(&frame);
    ebx(frame.limit);
    x = edi(from_edi() + from_eax());
    eax(from_esi());
    edi(x);
}

void start_range_wall_sprite_y(void)
{
    volatile RangeSpriteFrame frame;
    Dword y;
    sprite_frame(&frame);
    ebx(frame.width_work);
    y = ecx(from_ecx() - from_eax());
    eax(from_esi());
    frame.basis_y = from_esi();
    ecx(y);
}

extern int clipinsideboxline(long, long, long, long, long, long, long);
int check_range_wall_sprite_segment(void)
{
    volatile RangeSpriteFrame frame;
    Dword last_y, distance;
    sprite_frame(&frame);
    last_y = esi(from_ecx() + from_eax());
    distance = eax(frame.distance);
    distance = eax(distance + 1);
    return clipinsideboxline(frame.x, frame.y, frame.sprite_x, from_ecx(),
                             from_edi(), last_y, distance) != 0;
}

void apply_range_wall_sprite_offset(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword index, offset, repeat, bottom;
    sprite_frame(&frame);
    index = from_eax();
    offset = eax(*(const volatile Dword *)((const volatile unsigned char *)range_tile_animation + index));
    offset = eax((long)offset >> 16);
    eax(offset & 255);
    offset = edx((signed char)read_al());
    eax(0);
    al(sprite->y_repeat);
    repeat = from_eax();
    offset = eax(repeat * offset);
    bottom = ebx(frame.max_sprite_z);
    offset = eax(offset * 4UL);
    frame.max_sprite_z = ebx(bottom - offset);
}

void publish_range_wall_sprite_bounds(void)
{
    volatile RangeSpriteFrame frame;
    Dword height, bottom;
    unsigned char overlap;
    sprite_frame(&frame);
    height = eax(frame.limit);
    bottom = edx(frame.max_sprite_z);
    height = eax(height * 2UL);
    overlap = ch(1);
    bottom = edx(bottom - height);
    frame.overlap = overlap;
    frame.min_sprite_z = bottom;
}

typedef struct {
    long distance, last_y;
    RangeSpriteFrame frame;
} RangeWallClipStack;

extern void wall_clip_stack(volatile RangeWallClipStack *);
#pragma aux wall_clip_stack = "" parm [edx] modify exact [];

#pragma aux first_sprite_x_after_pushes value [ebx];
long first_sprite_x_after_pushes(void)
{
    volatile RangeWallClipStack stack;
    wall_clip_stack(&stack);
    return stack.frame.sprite_x;
}
