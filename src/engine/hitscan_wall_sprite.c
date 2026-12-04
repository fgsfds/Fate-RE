/* Intersect wall-aligned sprites and clip to their vertical extent.
 * Watcom register declarations preserve linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} HitWord;
typedef struct {
    Dword start_z, start_y, start_x;
    unsigned char before_sprite_bottom[0x18];
    Dword sprite_bottom;
    Dword hit_z_local, hit_y_local, hit_x_local;
    Dword lateral_x, sprite_projection, before_sector;
    const volatile char *sector;
    unsigned char before_sprite_tile[8];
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
extern unsigned char bh(unsigned char), from_bh(void);
#pragma aux bh = "" parm [bh] value [bh] modify exact [];
#pragma aux from_bh = "" value [bh] modify exact [];

int hitscan_wall_sprite_x_offset(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    Dword tile = eax(sprite->tile);
    Dword animation, offset;
    frame.sprite_tile = tile;
    animation = eax(picanm[tile]);
    animation = eax((long)animation >> 8);
    animation = eax(animation & 0xff);
    animation = edx((signed char)from_al());
    offset = eax(sprite->x_offset);
    eax(offset + animation);
    return (long)edx(edx(frame.sprite_flags) & 4) > 0;
}

void hitscan_wall_sprite_first_axis(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    Dword angle = ecx(sprite->angle);
    Dword index = edx(angle);
    Dword repeat;
    index = edx(index & 0x7ff);
    repeat = edi(sprite->x_repeat);
    index = edx(sintable[index]);
    frame.endpoint_scale_x = edx(index * repeat);
}

void hitscan_wall_sprite_second_axis(void)
{
    volatile HitScanFrame frame;
    Dword index = edx(from_ecx() + 0x600);
    Dword repeat = from_edi();
    Dword anim_offset = from_eax();
    Dword width;
    index = edx(index & 0x7ff);
    index = edx(sintable[index]);
    index = edx(index * repeat);
    width = edi(frame.sprite_tile);
    width = edi(tilesizx[width]);
    ecx(width);
    ecx((long)from_ecx() >> 1);
    ecx(from_ecx() + anim_offset);
    eax(frame.endpoint_scale_x);
    ebx(from_ecx());
    frame.endpoint_scale_y = index;
}

void hitscan_wall_sprite_first_x(void)
{
    volatile HitScanFrame frame;
    Dword x = edx(frame.sprite_x);
    ebx(from_edi());
    x = edx(x - from_eax());
    eax(frame.endpoint_scale_x);
    frame.sprite_x = x;
}

void hitscan_wall_sprite_second_x(void)
{
    volatile HitScanFrame frame;
    Dword x = edx(frame.sprite_x);
    ebx(from_ecx());
    x = edx(x + from_eax());
    eax(frame.endpoint_scale_y);
    frame.sprite_end_x = x;
}

int hitscan_wall_sprite_is_one_sided(void)
{
    volatile HitScanFrame frame;
    bh((unsigned char)frame.sprite_flags);
    edi(from_eax() + from_ebp());
    return (from_bh() & 64) != 0;
}

int hitscan_wall_sprite_front_face(void)
{
    volatile HitScanFrame frame;
    Dword a = ebx(frame.sprite_x);
    Dword x = ecx(frame.start_x);
    Dword y = edx(frame.start_y);
    Dword by = eax(from_edi());
    Dword b, ay;
    a = ebx(a - x);
    by = eax(by - y);
    a = ebx(a * by);
    b = edx(frame.sprite_end_x);
    b = edx(b - x);
    y = ecx(frame.start_y);
    ay = eax(from_ebp());
    ay = eax(ay - y);
    return (long)a >= (long)eax(ay * b);
}

int hitscan_wall_sprite_x_distance_sign(void)
{
    volatile HitScanFrame frame;
    Dword x = eax(frame.hit_x_local);
    x = eax(x - frame.start_x);
    edi(frame.start_y);
    return (long)x >= 0;
}

int hitscan_wall_sprite_y_distance_sign(void)
{
    volatile HitScanFrame frame;
    edx(from_eax());
    return (long)eax(eax(frame.hit_y_local) - from_edi()) >= 0;
}

int hitscan_wall_sprite_best_x_distance_sign(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *p = (const volatile Dword *)eax((Dword)frame.hit_x);
    Dword origin = edx(frame.start_x);
    Dword x = eax(*p);
    return (long)eax(x - origin) >= 0;
}

int hitscan_wall_sprite_best_y_distance_sign(void)
{
    volatile HitScanFrame frame;
    const volatile Dword *p;
    edx(from_eax());
    p = (const volatile Dword *)eax((Dword)frame.hit_y);
    return (long)eax(eax(*p) - from_edi()) >= 0;
}

int hitscan_wall_sprite_is_nearer(void)
{
    long best = eax(from_eax() + from_edx());
    return (long)from_ecx() <= best;
}

int hitscan_wall_sprite_height_and_alignment(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    Dword tile = eax(sprite->tile);
    Dword height = edx(tilesizy[tile]);
    eax(0);
    al(sprite->y_repeat);
    ecx(from_eax());
    ecx(from_ecx() * height);
    al((unsigned char)frame.sprite_flags);
    ecx(from_ecx() << 2);
    return from_al() & 0x80;
}

void hitscan_wall_sprite_centered_bottom(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    Dword half = eax(from_ecx());
    Dword z = edx(sprite->z);
    half = eax((long)half >> 1);
    frame.sprite_bottom = edx(z + half);
}

void hitscan_wall_sprite_bottom(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    frame.sprite_bottom = eax(sprite->z);
}

void hitscan_wall_sprite_offset_bottom(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    Dword anim = eax(*(const volatile Dword *)((const volatile char *)picanm + from_eax()));
    Dword offset, z;
    anim = eax((long)anim >> 16);
    anim = eax(anim & 0xff);
    offset = edx((signed char)from_al());
    eax(0);
    al(sprite->y_repeat);
    offset = eax(from_eax() * offset);
    z = esi(frame.sprite_bottom);
    offset = eax(offset << 2);
    frame.sprite_bottom = esi(z - offset);
}

int hitscan_wall_sprite_below_bottom(void)
{
    volatile HitScanFrame frame;
    long z = eax(frame.hit_z_local);
    long bottom = edi(frame.sprite_bottom);
    return z >= bottom;
}

int hitscan_wall_sprite_above_top(void)
{
    volatile HitScanFrame frame;
    long bottom = eax(from_edi());
    long z = edx(frame.hit_z_local);
    return (long)eax(bottom - from_ecx()) >= z;
}

extern int rintersect(Dword x, Dword y, Dword z, Dword ray_x, Dword ray_y, Dword ray_z,
                      Dword x0, Dword y0, Dword x1, Dword y1,
                      volatile Dword *hit_x, volatile Dword *hit_y, volatile Dword *hit_z);
#pragma aux rintersect parm [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx];

int hitscan_intersect_wall_sprite(void)
{
    volatile HitScanFrame frame;
    return rintersect(eax(frame.start_x), edx(frame.start_y), ebx(frame.start_z),
                      ecx(frame.ray_x), ebx(frame.ray_y), edx(frame.ray_z),
                      eax(frame.sprite_x), from_ebp(), edi(frame.sprite_end_x), from_edi(),
                      &frame.hit_x_local, &frame.hit_y_local, &frame.hit_z_local) != 0;
}
