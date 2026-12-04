/* Trace face sprites and publish the closest sprite hit.
 * Watcom register declarations preserve linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} HitWord;
typedef struct {
    Dword start_z, start_y, start_x;
    unsigned char before_hit_z[0x1c];
    Dword hit_z_local, hit_y_local, hit_x_local;
    Dword lateral_x, sprite_projection, before_sector;
    const volatile char *sector;
    unsigned char before_wall_dy[0xc];
    Dword wall_dy, wall_dx;
    const volatile Dword *first_wall;
    Dword sprite_z, sprite_flags, sprite_index, before_sprite_x;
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
    unsigned char remaining[22];
} HitScanSprite;

extern const volatile HitScanSprite game_sprites[];
extern const volatile short sector_sprite_head[], nextspritesect[], tilesizy[], tilesizx[];
extern const volatile Dword picanm[];

long hitscan_first_sector_sprite(void)
{
    volatile HitScanFrame frame;
    Dword sector = eax(frame.sector_index.words.low);
    return (long)eax(sector_sprite_head[sector]);
}

int hitscan_sprite_blocks_ray(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite;
    Dword offset = esi(from_ebx() * sizeof(HitScanSprite));
    sprite = (const volatile HitScanSprite *)esi(offset + (Dword)game_sprites);
    frame.sprite_flags = eax(sprite->flags);
    return ((const volatile unsigned char *)&frame.sprite_flags)[1] & 1;
}

void hitscan_select_sprite_position_and_alignment(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    frame.sprite_x = eax(sprite->x);
    frame.sprite_z = eax(sprite->z);
    eax(frame.sprite_flags);
    eax(from_eax() & 0x30);
}

int hitscan_face_sprite_is_in_front(void)
{
    volatile HitScanFrame frame;
    Dword x = eax(frame.sprite_x);
    Dword origin_x = ebx(frame.start_x);
    Dword ray_x = edx(frame.ray_x);
    Dword origin_y, y, ray_y;
    x = eax(x - origin_x);
    x = edx(ray_x * x);
    origin_y = ecx(frame.start_y);
    y = eax(from_ebp());
    ray_y = edi(frame.ray_y);
    y = eax(y - origin_y);
    y = eax(y * ray_y);
    frame.sprite_projection = edx(x + y);
    return (long)from_edx() > 0;
}

int hitscan_face_sprite_ray_length_nonzero(void)
{
    volatile HitScanFrame frame;
    Dword ry = edi(from_edi() * from_edi());
    Dword rx = eax(frame.ray_x);
    rx = eax(rx * from_eax());
    return edi(ry + rx) != 0;
}

void hitscan_face_sprite_z_inputs(void)
{
    volatile HitScanFrame frame;
    eax(frame.ray_z);
    ecx(from_edi());
    ebx(from_edx());
}

void hitscan_store_sprite_hit_z(void)
{
    volatile HitScanFrame frame;
    Dword z = edx(frame.start_z);
    frame.hit_z_local = edx(z + from_eax());
}

int hitscan_face_sprite_height_and_alignment(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    Dword tile = eax(sprite->tile);
    Dword height = edx(tilesizy[tile]);
    eax(0);
    al(sprite->y_repeat);
    ecx(from_eax());
    ecx(from_ecx() * height);
    dh((unsigned char)frame.sprite_flags);
    ecx(from_ecx() << 2);
    return from_dh() & 0x80;
}

void hitscan_center_face_sprite_height(void)
{
    volatile HitScanFrame frame;
    Dword half = eax(from_ecx());
    Dword pos = edx(frame.sprite_z);
    half = eax((long)half >> 1);
    frame.sprite_z = edx(pos + half);
}

int hitscan_face_sprite_z_offset_nonzero(void)
{
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    Dword tile = eax(sprite->tile);
    tile = eax(tile << 2);
    return ((const volatile unsigned char *)picanm)[tile + 2] != 0;
}

void hitscan_offset_face_sprite_height(void)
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
    z = ebx(frame.sprite_z);
    offset = eax(offset << 2);
    frame.sprite_z = ebx(z - offset);
}

int hitscan_face_sprite_below_bottom(void)
{
    volatile HitScanFrame frame;
    long hit_z = eax(frame.hit_z_local);
    long bottom = edx(frame.sprite_z);
    return hit_z > bottom;
}

int hitscan_face_sprite_above_top(void)
{
    volatile HitScanFrame frame;
    long bottom = eax(from_edx());
    long hit_z = ebx(frame.hit_z_local);
    return (long)eax(bottom - from_ecx()) > hit_z;
}

void hitscan_publish_sprite_hit(void)
{
    volatile HitScanFrame frame;
    volatile short *sector = (volatile short *)edx((Dword)frame.hit_sector);
    *sector = (short)eax(frame.sector_index.value);
    eax((Dword)frame.hit_wall);
    edx((Dword)frame.hit_sprite);
    *(volatile short *)from_eax() = -1;
    eax(frame.sprite_index);
    *(volatile short *)from_edx() = from_ax();
    edx((Dword)frame.hit_x);
    eax(frame.hit_x_local);
    *(volatile Dword *)from_edx() = from_eax();
    edx((Dword)frame.hit_y);
    eax(frame.hit_y_local);
    *(volatile Dword *)from_edx() = from_eax();
    edx((Dword)frame.hit_z);
    eax(frame.hit_z_local);
    *(volatile Dword *)from_edx() = from_eax();
}

long hitscan_next_sector_sprite(void)
{
    volatile HitScanFrame frame;
    Dword index = eax(frame.sprite_index);
    return (long)eax(nextspritesect[index]);
}

int hitscan_sprite_index_is_valid(void)
{
    volatile HitScanFrame frame;
    frame.sprite_index = from_eax();
    return (long)ebx(frame.sprite_index) >= 0;
}

void hitscan_advance_sector(void)
{
    volatile HitScanFrame frame;
    ++frame.sector_cursor.value;
}

int hitscan_has_another_sector(void)
{
    volatile HitScanFrame frame;
    ax((short)eax(frame.sector_cursor.value));
    return from_ax() < (short)frame.sector_count;
}

void hitscan_face_sprite_lateral_inputs(void)
{
    volatile HitScanFrame frame;
    Dword origin_y = ecx(frame.start_y);
    Dword sprite_y = edx(from_ebp());
    Dword ray_x = eax(frame.ray_x);
    Dword origin_x, sprite_x, ray_y;
    sprite_y = edx(sprite_y - origin_y);
    sprite_y = edx(sprite_y * ray_x);
    origin_x = ebx(frame.start_x);
    sprite_x = eax(frame.sprite_x);
    ray_y = ecx(frame.ray_y);
    sprite_x = eax(sprite_x - origin_x);
    sprite_x = eax(sprite_x * ray_y);
    ecx(from_edi());
    edx(sprite_y - sprite_x);
    eax(frame.ray_x);
    ebx(from_edx());
}

void hitscan_store_face_sprite_lateral_x(void)
{
    volatile HitScanFrame frame;
    frame.lateral_x = from_eax();
    eax(frame.ray_y);
}

int hitscan_face_sprite_lateral_within_width(void)
{
    volatile HitScanFrame frame;
    const volatile HitScanSprite *sprite = (const volatile HitScanSprite *)from_esi();
    Dword y_sq = eax(from_eax() * from_eax());
    Dword x_sq = edx(frame.lateral_x);
    Dword tile, width;
    x_sq = edx(x_sq * from_edx());
    ecx(from_ecx() ^ from_edi());
    x_sq = edx(x_sq + y_sq);
    tile = eax(sprite->tile);
    cl(sprite->x_repeat);
    tile = eax(tilesizx[tile]);
    width = ecx(from_ecx() * tile);
    width = ecx(width * from_ecx());
    width = ecx((long)width >> 7);
    return (long)x_sq <= (long)width;
}

void hitscan_prepare_face_sprite_hit_x(void)
{
    volatile HitScanFrame frame;
    ebx(frame.sprite_projection);
    eax(frame.ray_x);
    ecx(from_edi());
}

void hitscan_store_face_sprite_hit_x(void)
{
    volatile HitScanFrame frame;
    Dword origin_x = edx(frame.start_x);
    Dword hit_x = edx(origin_x + from_eax());
    eax(frame.ray_y);
    frame.hit_x_local = hit_x;
}

int hitscan_face_sprite_hit_y_and_x_distance(void)
{
    volatile HitScanFrame frame;
    Dword origin_y = edx(frame.start_y);
    Dword origin_x = ecx(frame.start_x);
    Dword hit_y = edx(origin_y + from_eax());
    Dword hit_x = eax(frame.hit_x_local);
    esi(frame.start_y);
    hit_x = eax(hit_x - origin_x);
    frame.hit_y_local = hit_y;
    return (long)hit_x >= 0;
}

int hitscan_face_sprite_at_least_as_near(void)
{
    long best = eax(from_eax() + from_edx());
    return (long)from_ebx() <= best;
}
