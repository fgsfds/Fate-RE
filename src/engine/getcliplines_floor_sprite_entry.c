/* Check the floor sprite plane and prepare its first projected corner.
 * Watcom register declarations preserve the linked slice boundaries.
 */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SectorWord;
typedef struct {
    Dword z, y, x;
    Dword y_repeat, sine, cosine, tile_height, tile_width;
    Dword y_basis, x_basis, sprite_z;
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
    signed char x_offset, y_offset;
    unsigned char before_angle[4];
    short angle;
    unsigned char unused[14];
} ClipSprite;



extern const volatile short range_tile_height[], range_tile_width[], range_sine[];
extern const volatile Dword range_tile_animation[];
extern unsigned char al(unsigned char), bl(unsigned char), cl(unsigned char), dl(unsigned char);
extern unsigned char from_al(void), from_bl(void), from_dl(void);
extern Dword from_edx(void);
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];

int clip_floor_sprite_is_too_high(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword clearance = edi(frame.ceiling_clearance);
    Dword z = eax(sprite->z);
    Dword lower;
    frame.sprite_z = eax(z + clearance);
    clearance = edx(frame.floor_clearance);
    z = eax(sprite->z);
    lower = ebx(frame.sprite_z);
    eax(z - clearance);
    z = edx(frame.z);
    return (long)z >= (long)lower;
}

int clip_floor_sprite_is_too_low(void)
{
    return (long)from_eax() >= (long)from_edx();
}

int clip_floor_sprite_is_one_sided(void)
{
    volatile ClipLinesFrame frame;
    bl(((const volatile unsigned char *)&frame.sprite_flags)[0]);
    return (from_bl() & 0x40) != 0;
}

int clip_floor_sprite_is_hidden(void)
{
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    al((long)from_edx() > (long)sprite->z);
    edx(0);
    dl(from_al());
    al((from_bl() & 8) == 0);
    return from_edx() == eax((Dword)from_al());
}

int clip_floor_sprite_flips_x_offset(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword tile = ebx(sprite->tile);
    Dword animation = eax(range_tile_animation[tile]);
    Dword x_offset, y_offset, flags;
    animation = eax((long)animation >> 8);
    eax(animation & 255);
    x_offset = edx((signed char)from_al());
    animation = eax(sprite->x_offset);
    eax(animation + x_offset);
    animation = edx(range_tile_animation[tile]);
    animation = edx((long)animation >> 16);
    edx(animation & 255);
    y_offset = ecx((signed char)from_dl());
    animation = edx(sprite->y_offset);
    edx(animation + y_offset);
    flags = ecx(frame.sprite_flags);
    return (long)ecx(flags & 4) > 0;
}

void flip_clip_floor_sprite_x_offset(void)
{
    eax(0UL - from_eax());
}

int clip_floor_sprite_flips_y_offset(void)
{
    volatile ClipLinesFrame frame;
    return (long)ecx(ecx(frame.sprite_flags) & 8) > 0;
}

void flip_clip_floor_sprite_y_offset(void)
{
    edx(0UL - from_edx());
}

void clip_floor_sprite_dimensions(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword angle = ecx(sprite->angle);
    Dword width, height;
    esi(angle + 512);
    frame.sine = ecx(range_sine[angle]);
    width = ecx(range_tile_width[from_ebx()]);
    height = ebx(range_tile_height[from_ebx()]);
    frame.tile_height = height;
    ebx(0);
    bl(sprite->y_repeat);
    frame.tile_width = width;
    frame.y_repeat = from_ebx();
}

void clip_floor_sprite_x_basis(void)
{
    volatile ClipLinesFrame frame;
    const volatile ClipSprite *sprite = (const volatile ClipSprite *)from_ebp();
    Dword half_width = ebx(frame.tile_width);
    ecx(0);
    half_width = ebx((long)half_width >> 1);
    cl(sprite->x_repeat);
    eax(from_eax() + half_width);
    frame.x_basis = eax(from_eax() * from_ecx());
}

void clip_floor_sprite_y_basis_and_phase(void)
{
    volatile ClipLinesFrame frame;
    Dword half_height = eax(frame.tile_height);
    Dword repeat;
    half_height = eax((long)half_height >> 1);
    half_height = eax(half_height + from_edx());
    repeat = edx(frame.y_repeat);
    edx(repeat * half_height);
    frame.cosine = esi(range_sine[esi(from_esi() & 2047)]);
}

void clip_floor_sprite_first_corner_operands(void)
{
    volatile ClipLinesFrame frame;
    ebx(frame.x_basis);
    eax(frame.sine);
    edi(from_edx());
    frame.y_basis = from_edx();
}
