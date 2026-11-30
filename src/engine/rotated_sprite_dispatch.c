/* Prepare inverse texture coordinates and dispatch rotated sprite columns. */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SpriteWord;
typedef struct {
    unsigned char before_steps[0x20];
    Dword texture_y_step, end_column, texture_v;
    unsigned char before_first_y[8];
    Dword first_y, first_x, old_framebuffer;
    Dword sine, cosine, clip_center, tile_width, y, origin_x, zoom;
    Dword shade_lookup, unused60, max_x, min_x, unused6c, first_column, unused74, texture_x_step;
    unsigned char before_inverse_sine[0x24];
    Dword inverse_sine, tile_pixels, tile_height, inverse_cosine;
    Dword pending_column, unused_b4, texture_u;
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

extern Dword ecx(Dword), from_ebp(void);
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
extern const volatile Dword viewingrange, skip_bank_switch, page;
extern volatile Dword use_software_framebuffer;
extern const volatile unsigned char video_backend, chainstat;
extern volatile Dword raster_group_palettes[], raster_group_increments[];

void rotated_sprite_aspect_step_sine_inputs(void)
{
    volatile RotatedSpriteFrame frame;
    Dword sine = eax(frame.inverse_sine);
    ebx(viewingrange);
    eax(0UL - sine);
}

void rotated_sprite_save_aspect_step_sine(void)
{
    volatile RotatedSpriteFrame frame;
    ebx(viewingrange);
    frame.texture_y_step = from_eax();
    eax(frame.inverse_cosine);
}

void rotated_sprite_save_aspect_step_cosine(void)
{
    volatile RotatedSpriteFrame frame;
    frame.texture_x_step = from_eax();
}

void rotated_sprite_save_unscaled_steps(void)
{
    volatile RotatedSpriteFrame frame;
    Dword sine = ecx(from_esi());
    frame.texture_y_step = from_esi();
    sine = ecx(0UL - sine);
    frame.texture_x_step = from_edx();
    frame.texture_y_step = sine;
}

void rotated_sprite_seed_first_column(void)
{
    volatile RotatedSpriteFrame frame;
    Dword min = eax(frame.min_x);
    edi(frame.first_x);
    ecx(65535);
    ebx(frame.texture_x_step);
    esi(0);
    min = eax((long)min >> 16);
    frame.pending_column = from_esi();
    frame.first_column = min;
    eax(frame.max_x);
}

void rotated_sprite_store_end_column(void)
{
    volatile RotatedSpriteFrame frame;
    Dword end = eax((long)from_eax() >> 16);
    frame.end_column = end;
}

void rotated_sprite_texture_x_inputs(void)
{
    volatile RotatedSpriteFrame frame;
    Dword first_y = eax(frame.first_y);
    ecx(from_ecx() - first_y);
    edi(frame.inverse_sine);
    esi(from_ecx());
    eax(from_ebp());
}

void rotated_sprite_texture_y_inputs(void)
{
    volatile RotatedSpriteFrame frame;
    edi(frame.inverse_cosine);
    ebx(frame.texture_y_step);
    frame.texture_u = from_eax();
    esi(from_ecx());
    eax(from_ebp());
}

int rotated_sprite_save_texture_v(void)
{
    volatile RotatedSpriteFrame frame;
    edx(from_eax());
    frame.texture_v = from_eax();
    al((unsigned char)frame.flags.value);
    return eax(al(from_al() & 4)) != 0;
}

void rotated_sprite_flip_texture_v(void)
{
    volatile RotatedSpriteFrame frame;
    Dword step = ecx(frame.texture_y_step);
    Dword c = ebx(from_edi());
    Dword h = eax(frame.tile_height);
    c = ebx(0UL - c);
    h = eax(h << 16);
    step = ecx(0UL - step);
    h = eax(h - 1);
    frame.inverse_cosine = c;
    h = eax(h - from_edx());
    frame.texture_y_step = step;
    frame.texture_v = h;
}

int rotated_sprite_uses_vesa(void)
{
    eax(0);
    al(video_backend);
    return from_eax() == 1;
}

int rotated_sprite_targets_alternate_page(void)
{
    volatile RotatedSpriteFrame frame;
    al((unsigned char)frame.flags.value);
    return eax(al(from_al() & 0x80)) != 0;
}

int rotated_sprite_bank_switch_locked(void)
{
    return esi(skip_bank_switch) != 0;
}

extern void select_vesa_draw_page(Dword p);
#pragma aux select_vesa_draw_page parm [eax] modify exact [eax ebx ecx edx];

void rotated_sprite_select_vesa_page(void)
{
    volatile RotatedSpriteFrame frame;
    frame.old_framebuffer = eax(use_software_framebuffer);
    eax(page);
    use_software_framebuffer = from_esi();
    select_vesa_draw_page(from_eax());
}

int rotated_sprite_is_chained(void)
{
    return chainstat != 0;
}

int rotated_sprite_uses_blending(void)
{
    volatile RotatedSpriteFrame frame;
    al((unsigned char)frame.flags.value);
    return eax(al(from_al() & 1)) != 0;
}

int rotated_sprite_angle_is_axis_aligned(void)
{
    volatile RotatedSpriteFrame frame;
    eax(frame.angle.value);
    ah(from_ah() & 3);
    return eax(from_ax()) == 0;
}

int rotated_sprite_tile_too_tall_for_columns(void)
{
    volatile RotatedSpriteFrame frame;
    return (long)frame.tile_height > 256;
}

int rotated_sprite_uses_solid_columns(void)
{
    volatile RotatedSpriteFrame frame;
    al((unsigned char)frame.flags.value);
    return eax(al(from_al() & 0x40)) != 0;
}

extern void setupvlineasm(Dword shift);
#pragma aux setupvlineasm parm [eax] modify exact [eax ebx ecx edx];
extern void setupmvlineasm(Dword shift);
#pragma aux setupmvlineasm parm [eax] modify exact [eax ebx ecx edx];

void rotated_sprite_setup_solid_columns(void)
{
    setupvlineasm(eax(24));
}

void rotated_sprite_setup_masked_columns(void)
{
    setupmvlineasm(eax(24));
}

void rotated_sprite_prepare_columns(void)
{
    volatile RotatedSpriteFrame frame;
    Dword v = ebx(frame.texture_v);
    Dword delta = ecx(frame.inverse_cosine);
    Dword palette = eax(frame.shade_lookup);
    v = ebx(v << 8);
    delta = ecx(delta << 8);
    raster_group_palettes[3] = palette;
    raster_group_palettes[2] = palette;
    raster_group_palettes[1] = palette;
    raster_group_palettes[0] = palette;
    frame.texture_v = v;
    frame.inverse_cosine = delta;
    raster_group_increments[3] = delta;
    raster_group_increments[2] = delta;
    raster_group_increments[1] = delta;
    raster_group_increments[0] = delta;
}
