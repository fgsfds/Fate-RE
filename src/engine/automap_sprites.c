/* Order automap floor sprites and read their projected geometry inputs. */
typedef unsigned long Dword;
typedef struct {
    Dword origin_y, origin_x;
    unsigned char before_sprite_cosine[4];
    Dword sprite_cosine, tile_width, pad_14, sort_gap;
    unsigned char before_sprite_sine[0x1c];
    Dword sprite_sine;
    Dword reference_y, unused_40, reference_x;
    Dword inverse_sine, inverse_cosine, first_wall, scaled_cosine, scaled_sine;
    Dword aspect_sine, aspect_cosine, bottom, left, top, right;
    const volatile char *sector_record;
    Dword sector_index, sprite_record, wall_count, vertex_count, sprite_count;
    const volatile char *wall_record;
    Dword corner_x, delta_y, clip_flags;
} AutomapFrame;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_esi(void), from_edi(void), from_ebp(void);
extern short ax(short), from_ax(void), from_dx(void);
extern unsigned char al(unsigned char), dl(unsigned char), from_al(void);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];

extern const volatile Dword window_left, window_top, window_right, window_bottom, viewingrange;
extern const volatile short numsectors, sintable[];
extern volatile Dword permanent_sprite_phase;
extern volatile unsigned char automap_drawn_sectors[];
extern const volatile unsigned char show_2d_sectors[], pow2char[];
extern const volatile char sector[], wall[];

typedef struct {
    Dword x, y, z;
    short status, tile;
    unsigned char before_scale[4];
    unsigned char x_repeat, y_repeat;
    signed char x_offset, y_offset;
    short sector, list;
    short angle, owner;
    unsigned char motion[12];
} AutomapSprite;

extern const volatile AutomapSprite automap_sprites[];
extern volatile AutomapSprite automap_sorted_sprites[];
extern const volatile Dword picanm[];
extern const volatile short tilesizx[];
extern short from_si(void);
extern unsigned char ah(unsigned char), from_al(void), from_dl(void);
extern short cx(short), from_cx(void);
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux from_si = "" value [si] modify exact [];
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
#pragma aux from_cx = "" value [cx] modify exact [];

void automap_advance_sector(void)
{
    volatile AutomapFrame frame;
    Dword index = edx(frame.sector_index);
    Dword record = ebx((Dword)frame.sector_record);
    index = edx(index + 1);
    record = ebx(record + 40);
    frame.sector_index = index;
    frame.sector_record = (const volatile char *)record;
}

int automap_has_next_sector(void)
{
    volatile AutomapFrame frame;
    Dword sector = esi(frame.sector_index);
    return (long)eax(numsectors) > (long)sector;
}

void automap_start_sprite_sort(void)
{
    volatile AutomapFrame frame;
    frame.sort_gap = eax(frame.sprite_count);
}

void automap_halve_sprite_sort_gap(void)
{
    volatile AutomapFrame frame;
    Dword gap = ecx(frame.sort_gap);
    esi(0);
    gap = ecx((long)gap >> 1);
    frame.clip_flags = from_esi();
    frame.sort_gap = gap;
}

void automap_sprite_sort_left_index(void)
{
    ebx(from_ebp());
}

void automap_sprite_sort_pair(void)
{
    volatile AutomapFrame frame;
    Dword gap = eax(frame.sort_gap);
    eax(gap + from_ebx());
    edx(from_ebx() * sizeof(AutomapSprite));
    eax(from_eax() * sizeof(AutomapSprite));
}

int automap_sprite_sort_depth_in_order(void)
{
    const volatile AutomapSprite *left = (const volatile AutomapSprite *)
          ((const volatile char *)automap_sorted_sprites + from_edx());
    const volatile AutomapSprite *right = (const volatile AutomapSprite *)
          ((const volatile char *)automap_sorted_sprites + from_eax());
    Dword b, z;
    Dword a = esi(left->owner);
    ecx(a * sizeof(AutomapSprite));
    b = edi(right->owner);
    b = edi(b * sizeof(AutomapSprite));
    z = ecx(*(const volatile Dword *)((const volatile char *)&automap_sprites[0].z + from_ecx()));
    return (long)z <= *(const volatile long *)((const volatile char *)&automap_sprites[0].z + b);
}

int automap_sprite_sort_before_begin(void)
{
    return (long)from_ebx() < 0;
}

void automap_swap_sprite_sort_pair(void)
{
    volatile AutomapFrame frame;
    volatile AutomapSprite *left = (volatile AutomapSprite *)
          ((volatile char *)automap_sorted_sprites + from_edx());
    volatile AutomapSprite *right = (volatile AutomapSprite *)
          ((volatile char *)automap_sorted_sprites + from_eax());
    cx(right->owner);
    left->owner = from_cx();
    edx(frame.sort_gap);
    right->owner = from_si();
    ebx(from_ebx() - from_edx());
}

void automap_advance_sprite_sort_pair(void)
{
    volatile AutomapFrame frame;
    ++frame.clip_flags;
}

void automap_read_sprite_sort_bounds(void)
{
    volatile AutomapFrame frame;
    eax(frame.sprite_count);
    edi(frame.sort_gap);
}

#pragma aux automap_read_sprite_sort_pair_index value [ebp];
Dword automap_read_sprite_sort_pair_index(void)
{
    volatile AutomapFrame frame;
    return frame.clip_flags;
}

int automap_has_sprite_sort_pair(void)
{
    eax(from_eax() - from_edi());
    return (long)from_eax() > (long)from_ebp();
}

int automap_has_smaller_sprite_sort_gap(void)
{
    return (long)from_edi() > 1;
}

void automap_start_sprite_draw(void)
{
    volatile AutomapFrame frame;
    Dword count = eax(frame.sprite_count);
    frame.sector_index = eax(count - 1);
}

int automap_read_queued_sprite(void)
{
    volatile AutomapFrame frame;
    const volatile AutomapSprite *sprite;
    Dword owner = eax(automap_sorted_sprites[from_edx()].owner);
    owner = eax(owner * sizeof(AutomapSprite));
    edx((Dword)automap_sprites);
    sprite = (const volatile AutomapSprite *)(from_edx() + owner);
    edx((Dword)sprite);
    ax(sprite->status);
    ah(0);
    al(from_al() & 0x30);
    eax(from_ax());
    frame.sprite_record = (Dword)sprite;
    return from_eax() == 32;
}

void automap_sprite_tile_offsets(void)
{
    volatile AutomapFrame frame;
    const volatile AutomapSprite *sprite = (const volatile AutomapSprite *)from_edx();
    Dword anim_x, x, anim_y;
    Dword tile = ecx(sprite->tile);
    sprite = (const volatile AutomapSprite *)ebx((Dword)frame.sprite_record);
    anim_x = edx(picanm[tile]);
    x = ebx(sprite->x_offset);
    anim_x = edx((long)anim_x >> 8);
    anim_y = eax(picanm[tile]);
    anim_x = edx(anim_x & 255);
    anim_y = eax((long)anim_y >> 16);
    anim_x = edx((long)(signed char)from_dl());
    anim_y = eax(anim_y & 255);
    ebx(x + anim_x);
    anim_y = edx((long)(signed char)from_al());
    sprite = (const volatile AutomapSprite *)eax((Dword)frame.sprite_record);
    eax(sprite->y_offset);
    edx(anim_y + from_eax());
}

int automap_sprite_has_x_flip(void)
{
    volatile AutomapFrame frame;
    const volatile AutomapSprite *sprite = (const volatile AutomapSprite *)eax((Dword)frame.sprite_record);
    ax(sprite->status);
    ah(0);
    al(from_al() & 4);
    eax(from_ax());
    return (long)from_eax() > 0;
}

int automap_sprite_has_y_flip(void)
{
    volatile AutomapFrame frame;
    const volatile AutomapSprite *sprite = (const volatile AutomapSprite *)eax((Dword)frame.sprite_record);
    ax(sprite->status);
    ah(0);
    al(from_al() & 8);
    eax(from_ax());
    return (long)from_eax() > 0;
}

void automap_flip_sprite_offset_x(void)
{
    ebx(0u - from_ebx());
}

void automap_flip_sprite_offset_y(void)
{
    edx(0u - from_edx());
}

void automap_sprite_axes_and_width(void)
{
    volatile AutomapFrame frame;
    const volatile AutomapSprite *sprite = (const volatile AutomapSprite *)esi((Dword)frame.sprite_record);
    Dword angle = esi(sprite->angle);
    Dword orthogonal = eax(angle + 512);
    orthogonal = eax(orthogonal & 2047);
    frame.sprite_cosine = eax(sintable[orthogonal]);
    frame.sprite_sine = eax(sintable[angle]);
    eax(from_ecx());
    frame.tile_width = ecx(tilesizx[from_ecx()]);
}
