/* Prepare a rotated sprite's texture origin, angle, and clip window. */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SpriteWord;
typedef struct {
    unsigned char before_angle_basis[0x40];
    Dword sine, cosine, clip_center, tile_width, y, origin_x, zoom;
    unsigned char before_height[0x4c];
    Dword tile_height;
    unsigned char before_angle[0x10];
    SpriteWord angle;
    unsigned char before_tile[0x14];
    SpriteWord tile;
    unsigned char before_flags[8];
    SpriteWord flags;
    Dword clip_left, clip_top, clip_right, clip_bottom;
} RotatedSpriteFrame;

extern const volatile short tilesizy[], tilesizx[], sintable[];
extern const volatile Dword picanm[];
extern Dword eax(Dword), ebx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_esi(void), from_edi(void);
extern short from_ax(void);
extern unsigned char al(unsigned char), ah(unsigned char), from_al(void), from_ah(void), from_dl(void);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];

int rotate_sprite_uses_corner_origin(void)
{
    volatile RotatedSpriteFrame frame;
    Dword tile, height, width;
    edi(from_eax());
    frame.y = from_edx();
    frame.zoom = from_ebx();
    frame.angle.value = from_ecx();
    tile = edx(frame.tile.words.low);
    height = eax(tilesizy[tile]);
    width = ebx(tilesizx[tile]);
    frame.tile_height = height;
    al((unsigned char)frame.flags.value);
    frame.tile_width = width;
    return eax(al(from_al() & 16)) != 0;
}

void rotate_sprite_anchor_at_corner(void)
{
    volatile RotatedSpriteFrame frame;
    edx(0);
    esi(0);
    frame.origin_x = from_edx();
}

void rotate_sprite_apply_tile_origin(void)
{
    volatile RotatedSpriteFrame frame;
    Dword tile = eax(from_edx());
    Dword anim_x = edx(picanm[from_edx()]);
    Dword anim_y = eax(picanm[tile]);
    Dword ox, oy, width, height;
    anim_x = edx((long)anim_x >> 8);
    anim_y = eax((long)anim_y >> 16);
    edx(anim_x & 0xff);
    eax(anim_y & 0xff);
    ox = ebx((signed char)from_dl());
    oy = esi((signed char)from_al());
    width = edx(frame.tile_width);
    height = eax(frame.tile_height);
    width = edx((long)width >> 1);
    height = eax((long)height >> 1);
    ox = ebx(ox + width);
    esi(oy + height);
    frame.origin_x = ox;
}

int rotate_sprite_flipped_vertically(void)
{
    volatile RotatedSpriteFrame frame;
    al((unsigned char)frame.flags.value);
    return eax(al(from_al() & 4)) != 0;
}

void rotate_sprite_reflect_origin_y(void)
{
    volatile RotatedSpriteFrame frame;
    Dword height = eax(frame.tile_height);
    height = eax(height - from_esi());
    esi(height);
}

int rotate_sprite_uses_scaled_view(void)
{
    volatile RotatedSpriteFrame frame;
    Dword angle = eax(frame.angle.words.low);
    angle = eax(angle + 512);
    angle = eax(angle & 2047);
    frame.cosine = eax(sintable[angle]);
    eax(frame.angle.value);
    ah(from_ah() & 7);
    angle = eax(from_ax());
    frame.sine = eax(sintable[angle]);
    al((unsigned char)frame.flags.value);
    return eax(al(from_al() & 2)) != 0;
}

int rotate_sprite_uses_clip_center(void)
{
    volatile RotatedSpriteFrame frame;
    Dword center, flags;
    al((unsigned char)frame.flags.value);
    al(from_al() & 8);
    center = edx(frame.clip_left);
    center = edx(center + frame.clip_right);
    center = edx(center + 2);
    flags = eax(from_al());
    center = edx(center << 15);
    edi(from_edi() - 0xa00000);
    frame.clip_center = center;
    return flags != 0;
}
