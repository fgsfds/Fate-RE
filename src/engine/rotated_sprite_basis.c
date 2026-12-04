/* Build the rotated sprite quad and pass the viewport clip bounds. */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SpriteWord;
typedef struct {
    unsigned char before_scaled_sine[0x20];
    Dword scaled_sine;
    unsigned char before_first_y[0x10];
    Dword first_y, first_x, before_sine;
    Dword sine, cosine, clip_center, tile_width, y, origin_x, zoom;
    unsigned char before_clip_edge[0x18];
    Dword clip_edge, scaled_cosine;
    unsigned char before_zoom_cos[0x24];
    Dword zoom_cosine, before_tile_height, tile_height, zoom_sine;
    unsigned char before_angle[0xc];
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

extern Dword ecx(Dword);
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
extern Dword from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];

extern const volatile Dword xdim, xdimen, viewingrange, viewingrange_reciprocal;
extern volatile Dword rx1[], ry1[];

void rotated_sprite_scale_to_viewport_width(void)
{
    ecx(320);
    ebx(xdimen);
}

void rotated_sprite_scale_to_screen_width(void)
{
    ecx(320);
    ebx(viewingrange);
    eax(xdim);
}

void rotated_sprite_save_screen_width(void)
{
    ebx(xdim);
}

void rotated_sprite_project_horizontal_center(void)
{
    volatile RotatedSpriteFrame frame;
    eax(from_edi());
    edi(frame.clip_center);
}

void rotated_sprite_project_vertical_center(void)
{
    volatile RotatedSpriteFrame frame;
    Dword top, bottom, y;
    edi(from_edi() + from_eax());
    top = eax(frame.clip_top);
    bottom = ecx(frame.clip_bottom);
    ebx(from_ebp());
    bottom = ecx(bottom + top);
    y = eax(frame.y);
    bottom = ecx(bottom + 2);
    eax(y - 0x640000);
    ecx(bottom << 15);
}

void rotated_sprite_update_vertical_center(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = ecx(from_ecx() + from_eax());
    eax(frame.zoom);
    frame.y = y;
}

void rotated_sprite_save_zoom(void)
{
    volatile RotatedSpriteFrame frame;
    frame.zoom = from_eax();
}

void rotated_sprite_basis_inputs(void)
{
    volatile RotatedSpriteFrame frame;
    ebx(frame.zoom);
    eax(frame.cosine);
}

void rotated_sprite_store_zoom_cosine(void)
{
    volatile RotatedSpriteFrame frame;
    ecx(from_eax());
    frame.zoom_cosine = from_eax();
    eax(frame.sine);
}

int rotated_sprite_store_zoom_sine(void)
{
    volatile RotatedSpriteFrame frame;
    edx(from_eax());
    frame.zoom_sine = from_eax();
    al((unsigned char)frame.flags.value);
    return eax(al(from_al() & 2)) != 0;
}

int rotated_sprite_draws_without_aspect_scale(void)
{
    volatile RotatedSpriteFrame frame;
    al((unsigned char)frame.flags.value);
    return eax(al(from_al() & 8)) != 0;
}

void rotated_sprite_aspect_cosine_inputs(void)
{
    volatile RotatedSpriteFrame frame;
    eax(frame.zoom_cosine);
    ebx(viewingrange_reciprocal);
}

void rotated_sprite_save_aspect_cosine(void)
{
    volatile RotatedSpriteFrame frame;
    ebx(viewingrange_reciprocal);
    frame.scaled_cosine = from_eax();
    eax(frame.zoom_sine);
}

void rotated_sprite_save_aspect_sine(void)
{
    volatile RotatedSpriteFrame frame;
    frame.scaled_sine = from_eax();
}

void rotated_sprite_save_unscaled_basis(void)
{
    volatile RotatedSpriteFrame frame;
    frame.scaled_cosine = from_ecx();
    frame.scaled_sine = from_edx();
}

void rotated_sprite_top_y(void)
{
    volatile RotatedSpriteFrame frame;
    Dword s = edx(frame.zoom_sine);
    Dword c, y;
    s = edx(s * frame.origin_x);
    c = eax(frame.zoom_cosine);
    c = eax(c * from_esi());
    c = eax(c + s);
    y = edx(frame.y);
    y = edx(y - c);
    eax(frame.tile_width);
    ry1[0] = y;
}

void rotated_sprite_other_y_corners(void)
{
    volatile RotatedSpriteFrame frame;
    Dword s = edx(frame.zoom_sine);
    Dword y0, h, y1, y3, y2, clip;
    s = edx(s * from_eax());
    y0 = eax(ry1[0]);
    h = ebx(frame.tile_height);
    y1 = eax(y0 + s);
    s = edx(frame.zoom_cosine);
    s = edx(s * h);
    ry1[1] = y1;
    y0 = eax(ry1[0]);
    y3 = eax(y0 + s);
    y1 = edx(ry1[1]);
    ry1[3] = y3;
    y2 = edx(y1 + y3);
    y0 = eax(ry1[0]);
    y2 = edx(y2 - y0);
    clip = eax(frame.clip_top);
    clip = eax(clip << 16);
    frame.clip_edge = clip;
    eax(ry1[0]);
    ry1[2] = y2;
}

void rotated_sprite_clip_bottom(void)
{
    volatile RotatedSpriteFrame frame;
    Dword clip = eax(frame.clip_bottom);
    frame.clip_edge = eax(clip << 16);
}

void rotated_sprite_left_x(void)
{
    volatile RotatedSpriteFrame frame;
    Dword c = eax(frame.scaled_cosine);
    Dword width, dx, height;
    c = eax(c * frame.origin_x);
    esi(from_esi() * frame.scaled_sine);
    width = ebx(frame.tile_width);
    dx = edx(frame.scaled_cosine);
    edx(dx * width);
    c = eax(c - from_esi());
    edi(from_edi() - c);
    height = ecx(frame.tile_height);
    rx1[0] = from_edi();
}

void rotated_sprite_other_x_corners(void)
{
    volatile RotatedSpriteFrame frame;
    Dword x1 = eax(from_edi() + from_edx());
    Dword s = edx(frame.scaled_sine);
    Dword x3, x2, clip;
    s = edx(s * from_ecx());
    rx1[1] = x1;
    x3 = eax(from_edi());
    x3 = eax(x3 - s);
    x1 = edx(rx1[1]);
    rx1[3] = x3;
    x2 = edx(x1 + x3);
    clip = eax(frame.clip_left);
    clip = eax(clip << 16);
    x2 = edx(x2 - from_edi());
    frame.clip_edge = clip;
    eax(from_edi());
    rx1[2] = x2;
}

void rotated_sprite_clip_right(void)
{
    volatile RotatedSpriteFrame frame;
    Dword clip = eax(frame.clip_right);
    frame.clip_edge = eax(clip << 16);
    ecx(frame.clip_edge);
}

extern int clip_rotated_sprite_polygon(Dword x0, Dword y0, Dword x1, Dword y1);
#pragma aux clip_rotated_sprite_polygon parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];

int rotated_sprite_clip_quad(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y1 = ecx(frame.clip_bottom);
    Dword x1 = ebx(frame.clip_right);
    Dword x = eax(rx1[0]);
    Dword y0 = edx(frame.clip_top);
    Dword y;
    frame.first_x = x;
    y1 = ecx(y1 + 1);
    x1 = ebx(x1 + 1);
    y0 = edx(y0 << 16);
    y = eax(ry1[0]);
    y1 = ecx(y1 << 16);
    frame.first_y = y;
    x = eax(frame.clip_left);
    x1 = ebx(x1 << 16);
    x = eax(x << 16);
    return clip_rotated_sprite_polygon(x, y0, x1, y1) >= 3;
}
