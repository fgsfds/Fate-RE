/* Dispatch collidable sprites and bound a face sprite in three dimensions.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SectorWord;
typedef struct {
    Dword z, y, x;
    unsigned char before_cross_x[0x14];
    Dword before_sprite_z[2], sprite_z;
    Dword max_x;
    Dword wall_hit_tag;
    Dword wall_end, sector_cursor, delta_y, delta_x;
    Dword min_y, min_x, max_y, mid_y, mid_x, radius, wall_delta_y;
    Dword sprite_flags;
    Dword end_y, end_x;
    SectorWord wall_index;
    Dword start_y, start_x, pending_sector;
    unsigned char blocks;
    unsigned char before_arguments[0x13];
    Dword goal_y;
    SectorWord first_sector;
    Dword wall_distance;
    Dword ceiling_clearance, floor_clearance;
    unsigned char mode;
} ClipLinesFrame;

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
    unsigned char shade, palette, clip_distance, filler, x_repeat;
    unsigned char y_repeat;
    unsigned char unused[22];
} ClipSprite;

extern const volatile ClipSprite clip_line_sprites[];
extern const volatile short clipsectorlist[], sector_sprite_head[], range_tile_height[];
extern const volatile Dword range_tile_animation[];
extern unsigned char al(unsigned char), from_al(void), bl(unsigned char), from_bl(void);
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];
extern Dword from_edx(void);
#pragma aux from_edx = "" value [edx] modify exact [];

void start_clip_sprite_lookup(void)
{
    volatile ClipLinesFrame frame;
    eax(0);
    frame.pending_sector = from_eax();
}

void clip_first_sector_sprite(void)
{
    Dword sector = eax(clipsectorlist[from_edx()]);
    eax(sector_sprite_head[sector]);
}

#pragma aux clip_line_sprite_offset parm [ebx] value [ebp];
Dword clip_line_sprite_offset(Dword index)
{
    return index * sizeof(ClipSprite);
}

#pragma aux clip_line_sprite_address value [ebp];
Dword clip_line_sprite_address(void)
{
    return from_ebp() + (Dword)clip_line_sprites;
}

int load_clip_sprite_flags(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    frame.sprite_flags = eax(sprite->flags);
    return frame.mode == 0;
}

long normal_clip_sprite_flags_or_skip(void)
{
    volatile ClipLinesFrame frame;
    return (((const volatile unsigned char *)&frame.sprite_flags)[0] & 1) ? (long)frame.sprite_flags : -1;
}

int clip_sprite_alternate_mode(void)
{
    volatile ClipLinesFrame frame;
    eax(0);
    al(frame.mode);
    return from_eax() == 1;
}

long alternate_clip_sprite_flags_or_skip(void)
{
    volatile ClipLinesFrame frame;
    return (((const volatile unsigned char *)&frame.sprite_flags)[1] & 1) ? (long)frame.sprite_flags : -1;
}

#pragma aux clip_sprite_alignment value [eax];
Dword clip_sprite_alignment(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    frame.start_x = eax(sprite->x);
    frame.start_y = eax(sprite->y);
    return eax(frame.sprite_flags) & 0x30;
}

int clip_sprite_alignment_below_wall(void)
{
    return from_eax() < 0x10;
}

int clip_sprite_alignment_is_floor(void)
{
    return from_eax() == 0x20;
}

int clip_sprite_is_face_aligned(void)
{
    return from_eax() == 0;
}

int clip_face_sprite_is_left(void)
{
    volatile ClipLinesFrame frame;
    return (long)eax(frame.start_x) < (long)frame.min_x;
}

int clip_face_sprite_is_right(void)
{
    volatile ClipLinesFrame frame;
    return (long)from_eax() > (long)frame.max_x;
}

int clip_face_sprite_is_above(void)
{
    volatile ClipLinesFrame frame;
    return (long)eax(frame.start_y) < (long)frame.min_y;
}

int clip_face_sprite_is_below(void)
{
    volatile ClipLinesFrame frame;
    return (long)from_eax() > (long)frame.max_y;
}

void clip_face_sprite_tile(void)
{
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    eax(sprite->tile);
}

int clip_face_sprite_is_centered(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword height = edx(range_tile_height[from_eax()]);
    Dword repeat;
    eax(0);
    repeat = al(sprite->y_repeat);
    repeat = ecx(from_eax());
    height = ecx(height * repeat);
    bl(((const volatile unsigned char *)&frame.sprite_flags)[0]);
    ecx(height << 2);
    return (from_bl() & 0x80) != 0;
}

void center_clip_face_sprite(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword offset = eax(from_ecx());
    Dword height = edx(sprite->z);
    offset = eax((long)offset >> 1);
    frame.sprite_z = edx(height + offset);
}

void set_clip_face_sprite_z(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    frame.sprite_z = eax(sprite->z);
}


void apply_clip_face_animation_z_offset(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    const volatile unsigned char *animation = (const volatile unsigned char *)range_tile_animation;
    Dword entry = eax(*(const volatile Dword *)(animation + from_eax()));
    Dword offset;
    entry = eax((long)entry >> 16);
    eax(entry & 255);
    offset = edx((signed char)from_al());
    eax(0);
    al(sprite->y_repeat);
    entry = eax(from_eax() * offset);
    esi(frame.sprite_z);
    entry = eax(entry << 2);
    frame.sprite_z = esi(from_esi() - entry);
}

int clip_face_sprite_is_too_high(void)
{
    volatile ClipLinesFrame frame;
    Dword top = eax(frame.sprite_z);
    Dword clearance = edx(frame.ceiling_clearance);
    Dword bottom = edi(frame.sprite_z);
    top = eax(top - from_ecx());
    bottom = edi(bottom + clearance);
    eax(top - frame.floor_clearance);
    edx(frame.z);
    frame.sprite_z = bottom;
    return (long)from_edx() >= (long)bottom;
}

int clip_face_sprite_is_too_low(void)
{
    return (long)from_eax() >= (long)from_edx();
}

int orient_face_sprite_vertical_line(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword radius = edi(sprite->clip_distance);
    Dword distance = esi(frame.wall_distance);
    Dword direction;
    radius = edi(radius << 2);
    direction = eax(frame.delta_x);
    edi(radius + distance);
    return (long)direction >= 0;
}

void stage_face_sprite_vertical_tag(void)
{
    volatile ClipLinesFrame frame;
    eax(frame.wall_index.words.low);
    ecx(frame.start_y);
    eax(from_eax() + 0xc000);
    edx(frame.start_y);
}

int orient_face_sprite_horizontal_line(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword radius, distance, direction;
    eax(0);
    al(sprite->clip_distance);
    distance = edi(frame.wall_distance);
    radius = eax(from_eax() << 2);
    direction = edx(frame.delta_y);
    edi(distance + radius);
    return (long)direction >= 0;
}

void stage_face_sprite_horizontal_tag(void)
{
    volatile ClipLinesFrame frame;
    eax(frame.wall_index.words.low);
    edx(frame.start_y);
    ebx(frame.start_x);
    eax(from_eax() + 0xc000);
    edx(from_edx() - from_edi());
    ebx(from_ebx() - from_edi());
}
