/* Expand a floor sprite's collision quad and test its edges around the query point.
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
    Dword span, corner2_x, corner3_y, x_basis, margin_x;
    unsigned char before_corner3_x[0x1c];
    Dword corner3_x, corner2_y;
    unsigned char before_y_basis[4];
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

extern const volatile short range_sine[];
extern Dword from_esi(void), from_edi(void);
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
extern unsigned char read_bh(void);
#pragma aux read_bh = "" value [bh] modify exact [];
extern void floor_frame(volatile RangeSpriteFrame *);
#pragma aux floor_frame = "" parm [ebx] modify exact [];

void finish_floor_corner_x(void)
{
    volatile RangeSpriteFrame frame;
    Dword query, position, cosine, x;
    floor_frame(&frame);
    query = edx(frame.x);
    position = ebx(frame.sprite_x);
    cosine = esi(frame.cosine);
    edi(frame.x_basis);
    x = eax(from_eax() - query);
    esi(0UL - cosine);
    position = ebx(position + x);
    eax(frame.sine);
    frame.sprite_x = position;
    ebx(frame.y_basis);
}

void finish_floor_corner_y(void)
{
    volatile RangeSpriteFrame frame;
    Dword delta, repeat, span;
    floor_frame(&frame);
    delta = eax(from_eax() - frame.y);
    repeat = edi(frame.x_repeat);
    ecx(from_ecx() + delta);
    span = eax(frame.width);
    span = eax(span * repeat);
    frame.span = span;
    ebx(span);
    eax(frame.sine);
    edi(frame.sprite_x);
}

void project_floor_sprite_width_y(void)
{
    volatile RangeSpriteFrame frame;
    floor_frame(&frame);
    edi(from_edi() - from_eax());
    eax(frame.cosine);
}

void scale_floor_sprite_height(void)
{
    volatile RangeSpriteFrame frame;
    Dword repeat, span;
    floor_frame(&frame);
    repeat = edx(frame.y_repeat);
    esi(from_ecx() + from_eax());
    span = eax(frame.height);
    span = eax(span * repeat);
    frame.span = span;
    ebx(span);
    eax(frame.cosine);
}

void finish_floor_side_x(void)
{
    volatile RangeSpriteFrame frame;
    Dword delta, x;
    floor_frame(&frame);
    delta = ebx(from_eax());
    frame.limit = from_eax();
    delta = ebx(0UL - delta);
    frame.limit = delta;
    x = eax(delta + from_edi());
    frame.corner2_x = x;
    x = eax(frame.sprite_x);
    x = eax(x + delta);
    ebx(frame.span);
    frame.corner3_x = x;
    eax(frame.sine);
}

void finish_floor_side_y(void)
{
    volatile RangeSpriteFrame frame;
    Dword delta;
    floor_frame(&frame);
    delta = ebx(from_eax());
    frame.limit = from_eax();
    delta = ebx(0UL - delta);
    frame.limit = delta;
    frame.corner2_y = eax(delta + from_esi());
    frame.corner3_y = eax(delta + from_ecx());
}

void prepare_floor_margin_x(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword distance, angle;
    short sine;
    floor_frame(&frame);
    distance = eax(frame.distance);
    frame.margin_x = eax(distance + 4);
    angle = eax(sprite->angle);
    angle = eax(angle + 256);
    angle = eax(angle & 2047);
    sine = ax(range_sine[angle]);
    ebx(frame.margin_x);
    eax(sine);
}

void prepare_floor_margin_y(void)
{
    volatile RangeSpriteFrame frame;
    const volatile RangeSprite *sprite = (const volatile RangeSprite *)from_ebp();
    Dword angle;
    floor_frame(&frame);
    frame.margin_x = from_eax();
    angle = eax(sprite->angle);
    angle = eax(angle - 256u);
    angle = eax(angle & 2047);
    eax(ax(range_sine[angle]));
}

#define FLOOR_EBP_SAMPLE(name, field) \
Dword name(void) \
{ \
    volatile RangeSpriteFrame frame; \
    floor_frame(&frame); \
    return frame.field; \
}
#pragma aux floor_load_corner0_x value [ebp];
#pragma aux floor_load_corner3_x value [ebp];
#pragma aux floor_load_corner3_y value [ebp];
FLOOR_EBP_SAMPLE(floor_load_corner0_x, sprite_x)
FLOOR_EBP_SAMPLE(floor_load_corner3_x, corner3_x)
FLOOR_EBP_SAMPLE(floor_load_corner3_y, corner3_y)

#pragma aux floor_add_margin_x value [ebp];
Dword floor_add_margin_x(void)
{
    return from_ebp() + from_edx();
}

#pragma aux floor_add_margin_y value [ebp];
Dword floor_add_margin_y(void)
{
    return from_ebp() + from_eax();
}

#pragma aux floor_sub_margin_x value [ebp];
Dword floor_sub_margin_x(void)
{
    return from_ebp() - from_edx();
}

void expand_floor_corners_01(void)
{
    volatile RangeSpriteFrame frame;
    Dword mx, x;
    floor_frame(&frame);
    mx = edx(frame.margin_x);
    x = ebx(frame.corner2_x);
    edi(from_edi() - from_eax());
    ecx(from_ecx() + from_eax());
    x = ebx(x - mx);
    esi(from_esi() + mx);
    frame.sprite_x = from_ebp();
    frame.corner2_x = x;
}

void expand_floor_corners_23(void)
{
    volatile RangeSpriteFrame frame;
    Dword y;
    floor_frame(&frame);
    y = ebx(frame.corner2_y);
    y = ebx(y - from_eax());
    frame.corner3_x = from_ebp();
    frame.corner2_y = y;
}

int floor_edge01_crosses_axis(void)
{
    volatile RangeSpriteFrame frame;
    Dword a;
    floor_frame(&frame);
    a = eax(from_ecx());
    a = eax(a ^ from_esi());
    frame.corner3_y = from_ebp();
    return (long)from_eax() < 0;
}

int floor_edge01_changes_quadrant(void)
{
    volatile RangeSpriteFrame frame;
    Dword x;
    floor_frame(&frame);
    x = eax(frame.sprite_x);
    return (long)eax(x ^ from_edi()) < 0;
}

void test_floor_edge01(void)
{
    volatile RangeSpriteFrame frame;
    Dword x, y, other;
    floor_frame(&frame);
    x = eax(frame.sprite_x);
    x = eax(from_eax() * from_esi());
    other = edx(from_edi());
    other = edx(other * from_ecx());
    al((long)x < (long)other);
    ah(read_al());
    al((long)from_ecx() < (long)from_esi());
    bh(frame.overlap);
    al(read_al() ^ read_ah());
    frame.overlap = bh(read_bh() ^ read_al());
}

int floor_edge01_on_positive_side(void)
{
    volatile RangeSpriteFrame frame;
    floor_frame(&frame);
    return (long)frame.sprite_x >= 0;
}

void toggle_floor_sprite_overlap(void)
{
    volatile RangeSpriteFrame frame;
    floor_frame(&frame);
    frame.overlap ^= 1;
}

int floor_edge12_crosses_axis(void)
{
    volatile RangeSpriteFrame frame;
    floor_frame(&frame);
    return (long)eax(eax(frame.corner2_y) ^ from_esi()) < 0;
}

int floor_edge12_changes_quadrant(void)
{
    volatile RangeSpriteFrame frame;
    floor_frame(&frame);
    return (long)eax(eax(frame.corner2_x) ^ from_edi()) < 0;
}

void test_floor_edge12(void)
{
    volatile RangeSpriteFrame frame;
    Dword y, a, b;
    floor_frame(&frame);
    y = edx(frame.corner2_y);
    a = edi(from_edi() * y);
    b = eax(frame.corner2_x);
    b = eax(from_eax() * from_esi());
    al((long)a < (long)b);
    ah(read_al());
    al((long)from_esi() < (long)from_edx());
    frame.overlap ^= al(read_al() ^ read_ah());
}

int floor_edge12_on_positive_side(void)
{
    return (long)from_edi() >= 0;
}

int floor_edge23_crosses_axis(void)
{
    volatile RangeSpriteFrame frame;
    Dword y, other;
    floor_frame(&frame);
    y = eax(frame.corner2_y);
    other = esi(frame.corner3_y);
    return (long)eax(y ^ other) < 0;
}

int floor_edge23_changes_quadrant(void)
{
    volatile RangeSpriteFrame frame;
    Dword x, other;
    floor_frame(&frame);
    x = eax(frame.corner2_x);
    other = edi(frame.corner3_x);
    return (long)eax(x ^ other) < 0;
}

void test_floor_edge23(void)
{
    volatile RangeSpriteFrame frame;
    Dword x, y, other;
    floor_frame(&frame);
    x = eax(frame.corner2_x);
    x = eax(from_eax() * from_esi());
    y = ebx(frame.corner2_y);
    other = edx(from_edi());
    other = edx(other * y);
    al((long)x < (long)other);
    ah(read_al());
    al((long)y < (long)from_esi());
    dh(frame.overlap);
    al(read_al() ^ read_ah());
    frame.overlap = dh(read_dh() ^ read_al());
}

int floor_edge23_on_positive_side(void)
{
    volatile RangeSpriteFrame frame;
    floor_frame(&frame);
    return (long)frame.corner2_x >= 0;
}

int floor_edge30_crosses_axis(void)
{
    volatile RangeSpriteFrame frame;
    floor_frame(&frame);
    return (long)eax(eax(frame.corner3_y) ^ from_ecx()) < 0;
}

int floor_edge30_changes_quadrant(void)
{
    volatile RangeSpriteFrame frame;
    Dword x, other;
    floor_frame(&frame);
    x = eax(frame.corner3_x);
    other = edi(frame.sprite_x);
    return (long)eax(x ^ other) < 0;
}

void test_floor_edge30(void)
{
    volatile RangeSpriteFrame frame;
    Dword x, y, other;
    floor_frame(&frame);
    x = edx(frame.corner3_x);
    x = edx(from_edx() * from_ecx());
    y = ebx(frame.corner3_y);
    other = eax(from_edi());
    other = eax(other * y);
    al((long)x < (long)other);
    ah(read_al());
    al((long)from_ecx() > (long)y);
    bh(frame.overlap);
    al(read_al() ^ read_ah());
    frame.overlap = bh(read_bh() ^ read_al());
}

int floor_edge30_on_positive_side(void)
{
    volatile RangeSpriteFrame frame;
    floor_frame(&frame);
    return (long)frame.corner3_x >= 0;
}
