/* Project a hitscan onto floor-aligned sprites.
 * Watcom register declarations preserve linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} HitWord;
typedef struct {
    Dword start_z, start_y, start_x;
    Dword repeat_y, repeat_x, tile_height, tile_width, angle_sine, unused_20;
    Dword sprite_bottom;
    Dword hit_z_local, hit_y_local, hit_x_local;
    Dword lateral_x, sprite_projection, before_sector;
    const volatile char *sector;
    Dword corner_d_x, corner_c_x;
    Dword sprite_tile, endpoint_scale_y, endpoint_scale_x;
    const volatile Dword *first_wall;
    Dword sprite_z, sprite_flags, sprite_index, sprite_end_x;
    Dword sprite_x, before_sector_index;
    HitWord sector_index;
    Dword sector_count;
    HitWord sector_cursor;
    unsigned char before_ray[0x10];
    Dword ray_x, ray_y, ray_z;
    volatile short *hit_sector, *hit_wall, *hit_sprite;
    volatile Dword *hit_x, *hit_y, *hit_z;
} HitScanFrame;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
extern short from_ax(void);
#pragma aux from_ax = "" value [ax] modify exact [];

extern const volatile char sector[], wall[];
extern volatile short clipsectorlist[];
extern short ax(short), dx(short), from_cx(void), from_dx(void);
extern unsigned char al(unsigned char), ah(unsigned char), from_al(void);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];

extern Dword from_edi(void), from_esi(void), from_ebp(void);
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern unsigned char cl(unsigned char), dh(unsigned char), from_dh(void);
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
#pragma aux from_dh = "" value [dh] modify exact [];

typedef struct {
    Dword x, y, z;
    short flags, tile;
    unsigned char before_repeat[4];
    unsigned char x_repeat, y_repeat;
    signed char x_offset, y_offset;
    short sector, status, angle;
    unsigned char remaining[14];
} HitScanSprite;

extern const volatile HitScanSprite game_sprites[];
extern const volatile short sector_sprite_head[], nextspritesect[], tilesizy[], tilesizx[];
extern const volatile Dword picanm[];

extern const volatile short sintable[];
extern unsigned char bl(unsigned char), from_bl(void), from_dl(void);
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];

int hitscan_floor_sprite_ray_has_slope(void)
{
    volatile HitScanFrame frame;
    return edi(frame.ray_z) != 0;
}

int hitscan_floor_sprite_is_in_front(void)
{
    volatile HitScanFrame frame;
    Dword z = eax(frame.sprite_z);
    Dword origin = edx(frame.start_z);
    frame.hit_z_local = z;
    z = eax(z - origin);
    return (long)eax(z ^ from_edi()) >= 0;
}

int hitscan_floor_sprite_asymmetric_side(void)
{
    volatile HitScanFrame frame;
    Dword z = eax(frame.start_z);
    unsigned char below = ((long)z > (long)frame.sprite_z);
    edx(eax(below));
    bl((unsigned char)frame.sprite_flags);
    edx(from_edx() & 0xff);
    eax((from_bl() & 8) == 0);
    return from_eax() != from_edx();
}

void hitscan_floor_sprite_project_x_inputs(void)
{
    volatile HitScanFrame frame;
    Dword z = eax(frame.hit_z_local);
    Dword origin = edi(frame.start_z);
    ecx(frame.ray_z);
    ebx(frame.ray_x);
    eax(z - origin);
}

void hitscan_floor_sprite_project_y_inputs(void)
{
    volatile HitScanFrame frame;
    Dword x = edx(frame.start_x);
    Dword z;
    x = edx(x + from_eax());
    z = eax(frame.hit_z_local);
    ebx(frame.ray_y);
    eax(z - from_edi());
    frame.hit_x_local = x;
}

int hitscan_floor_sprite_store_y_and_x_distance(void)
{
    volatile HitScanFrame frame;
    Dword y = edx(frame.start_y);
    Dword ox = ebx(frame.start_x);
    Dword x;
    y = edx(y + from_eax());
    x = eax(frame.hit_x_local);
    ecx(frame.start_y);
    x = eax(x - ox);
    frame.hit_y_local = y;
    return (long)x >= 0;
}

int hitscan_floor_sprite_y_distance_sign(void)
{
    volatile HitScanFrame frame;
    edx(from_eax());
    return (long)eax(eax(frame.hit_y_local) - from_ecx()) >= 0;
}

int hitscan_floor_sprite_best_x_distance_sign(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *hit = (const volatile Dword *)eax((Dword)frame.hit_x);
    Dword x = eax(*hit);
    return (long)eax(x - from_ebx()) >= 0;
}

int hitscan_floor_sprite_best_y_distance_sign(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *hit;
    Dword y;
    edx(from_eax());
    hit = (const volatile Dword *)eax((Dword)frame.hit_y);
    ebx(frame.start_y);
    y = eax(*hit);
    return (long)eax(y - from_ebx()) >= 0;
}

void hitscan_floor_sprite_texture_offsets(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    Dword tile = eax(sprite->tile);
    Dword x, y, offset;
    frame.sprite_tile = tile;
    ecx(tile);
    x = eax(picanm[tile]);
    x = eax((long)x >> 8);
    x = eax(x & 0xff);
    x = edx((signed char)from_al());
    offset = eax(sprite->x_offset);
    eax(offset + x);
    y = edx(picanm[from_ecx()]);
    y = edx((long)y >> 16);
    y = edx(y & 0xff);
    offset = ebx(sprite->y_offset);
    y = edx((signed char)from_dl());
    edx(y + offset);
}

int hitscan_floor_sprite_flip_x(void)
{
    volatile HitScanFrame frame;
    return (long)ebx(ebx(frame.sprite_flags) & 4) > 0;
}

int hitscan_floor_sprite_flip_y(void)
{
    volatile HitScanFrame frame;
    return (long)ebx(ebx(frame.sprite_flags) & 8) > 0;
}

void hitscan_negate_floor_sprite_y_offset(void)
{
    edx(0UL - from_edx());
}

void hitscan_floor_sprite_tile_and_repeat(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    Dword angle = edi(sprite->angle);
    Dword sine, tile, size;
    ecx(angle + 512);
    sine = ebx(sintable[angle]);
    tile = edi(frame.sprite_tile);
    frame.angle_sine = sine;
    size = ebx(tilesizx[tile]);
    frame.tile_width = size;
    ebx(0);
    bl(sprite->x_repeat);
    frame.repeat_x = from_ebx();
    size = ebx(tilesizy[tile]);
    frame.tile_height = size;
    ebx(0);
    bl(sprite->y_repeat);
    esi(frame.tile_width);
    frame.repeat_y = from_ebx();
}

void hitscan_floor_sprite_scaled_origin(void)
{
    volatile HitScanFrame frame;
    Dword half = esi((long)from_esi() >> 1);
    Dword x_repeat = ebx(frame.repeat_x);
    Dword x = eax(from_eax() + half);
    Dword y, repeat;
    ebx(x_repeat * x);
    y = eax(frame.tile_height);
    y = eax((long)y >> 1);
    y = eax(y + from_edx());
    repeat = edx(frame.repeat_y);
    edx(repeat * y);
}

void hitscan_floor_sprite_corner_basis(void)
{
    volatile HitScanFrame frame;
    Dword angle = ecx(from_ecx() & 0x7ff);
    Dword cosine;
    angle = ecx(angle + from_ecx());
    cosine = ecx(*(const volatile short *)((const volatile char *)sintable + angle));
    esi(cosine);
    frame.endpoint_scale_x = from_ebx();
    eax(frame.angle_sine);
    edi(from_edx());
    frame.endpoint_scale_y = from_edx();
}

void hitscan_floor_sprite_relative_x(void)
{
    volatile HitScanFrame frame;
    Dword x = esi(frame.hit_x_local);
    Dword sprite_x = edi(frame.sprite_x);
    Dword delta;
    ebx(frame.endpoint_scale_y);
    delta = eax(from_eax() - x);
    esi(from_ecx());
    sprite_x = edi(sprite_x + delta);
    eax(frame.angle_sine);
    frame.sprite_x = sprite_x;
    esi(0UL - from_esi());
    edi(frame.endpoint_scale_x);
}

void hitscan_floor_sprite_width_and_relative_y(void)
{
    volatile HitScanFrame frame;
    Dword width = esi(frame.tile_width);
    Dword repeat = ebx(frame.repeat_x);
    ebx(repeat * width);
    eax(from_eax() - frame.hit_y_local);
}

void hitscan_floor_sprite_corner_second_x(void)
{
    volatile HitScanFrame frame;
    Dword x = edx(frame.sprite_x);
    x = edx(x - from_eax());
    eax(from_ecx());
    frame.sprite_end_x = x;
}

void hitscan_floor_sprite_lower_xs(void)
{
    volatile HitScanFrame frame;
    Dword delta = ecx(from_eax());
    Dword x = eax(frame.sprite_end_x);
    delta = ecx(0UL - delta);
    frame.corner_c_x = eax(x + delta);
    x = eax(frame.sprite_x);
    frame.corner_d_x = eax(x + delta);
    eax(frame.angle_sine);
}

extern unsigned char from_ah(void), dl(unsigned char);
#pragma aux from_ah = "" value [ah] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];

int hitscan_floor_sprite_y_corners(void)
{
    Dword delta = ecx(from_eax());
    Dword y = edx(from_ebp());
    delta = ecx(0UL - delta);
    esi(from_edi() + delta);
    al(0);
    y = edx(y ^ from_edi());
    ecx(delta + from_ebp());
    return (long)y < 0;
}

int hitscan_floor_first_edge_x_changes_sign(void)
{
    volatile HitScanFrame frame;
    Dword x = edx(frame.sprite_x);
    return (long)edx(x ^ frame.sprite_end_x) < 0;
}

void hitscan_floor_first_edge_crossing(void)
{
    volatile HitScanFrame frame;
    Dword b = ebx(frame.sprite_x);
    Dword a;
    b = ebx(b * from_edi());
    a = edx(frame.sprite_end_x);
    a = edx(a * from_ebp());
    ah((long)b < (long)a);
    al((long)from_ebp() < (long)from_edi());
    al(from_al() ^ from_ah());
}

int hitscan_floor_second_edge_y_changes_sign(void)
{
    Dword y = edx(from_edi());
    return (long)edx(y ^ from_esi()) < 0;
}

int hitscan_floor_second_edge_x_changes_sign(void)
{
    volatile HitScanFrame frame;
    Dword b = edx(frame.sprite_end_x);
    Dword c = ebx(frame.corner_c_x);
    return (long)edx(b ^ c) < 0;
}

void hitscan_floor_second_edge_crossing(void)
{
    volatile HitScanFrame frame;
    Dword b, c;
    c = ebx(from_ebx() * from_edi());
    b = edx(frame.sprite_end_x);
    b = edx(b * from_esi());
    ah((long)b < (long)c);
    dl(from_ah());
    ah((long)from_edi() < (long)from_esi());
    ah(from_ah() ^ from_dl());
    al(from_al() ^ from_ah());
}

int hitscan_floor_third_edge_y_changes_sign(void)
{
    Dword y = edx(from_esi());
    return (long)edx(y ^ from_ecx()) < 0;
}

int hitscan_floor_third_edge_x_changes_sign(void)
{
    volatile HitScanFrame frame;
    Dword c = edx(frame.corner_c_x);
    Dword d = edi(frame.corner_d_x);
    return (long)edx(c ^ d) < 0;
}

void hitscan_floor_third_edge_crossing(void)
{
    volatile HitScanFrame frame;
    Dword c = edx(frame.corner_c_x);
    Dword d;
    c = edx(c * from_ecx());
    d = ebx(from_edi());
    d = ebx(d * from_esi());
    ah((long)c < (long)d);
    dl(from_ah());
    ah((long)from_esi() < (long)from_ecx());
    ah(from_ah() ^ from_dl());
    al(from_al() ^ from_ah());
}

int hitscan_floor_last_edge_y_changes_sign(void)
{
    Dword y = edx(from_ecx());
    return (long)edx(y ^ from_ebp()) < 0;
}

int hitscan_floor_last_edge_x_changes_sign(void)
{
    volatile HitScanFrame frame;
    Dword d = edx(frame.corner_d_x);
    Dword a = ebx(frame.sprite_x);
    return (long)edx(d ^ a) < 0;
}

void hitscan_floor_last_edge_crossing(void)
{
    volatile HitScanFrame frame;
    Dword d = esi(frame.corner_d_x);
    Dword a;
    d = esi(d * from_ebp());
    a = edx(from_ebx());
    a = edx(a * from_ecx());
    ah((long)d < (long)a);
    dl(from_ah());
    ah((long)from_ecx() < (long)from_ebp());
    ah(from_ah() ^ from_dl());
    al(from_al() ^ from_ah());
}

void hitscan_toggle_floor_sprite_crossing(void)
{
    al(from_al() ^ 1);
}

int hitscan_floor_sprite_has_crossing(void)
{
    return from_al() != 0;
}
