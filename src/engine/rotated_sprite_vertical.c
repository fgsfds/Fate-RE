/* Set up vertical sprite rasterization and clip each column. */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SpriteWord;
typedef struct {
    unsigned char before_steps[0x20];
    Dword texture_y_step, end_column, texture_v;
    Dword current_y, before_first_y;
    Dword first_y, first_x, old_framebuffer;
    Dword sine, cosine, clip_center, tile_width, y, origin_x, zoom;
    Dword shade_lookup, tile_row, max_x, min_x, drawn_rows, first_column, unused74, texture_x_step;
    Dword texture_column, before_texture_row, texture_row;
    unsigned char before_bottom_edge[8];
    Dword bottom_edge, column_destination, top_edge, before_inverse_sine;
    Dword inverse_sine, tile_pixels, tile_height, inverse_cosine;
    Dword pending_column, previous_top, texture_u;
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
extern unsigned char dl(unsigned char);
#pragma aux dl = "" parm [dl] value [dl] modify exact [];

extern const volatile short upper_clip_edge[], lower_plane_edge[], startumost[], startdmost[];

int rotated_sprite_select_column_material(void)
{
    volatile RotatedSpriteFrame frame;
    al((unsigned char)frame.flags.value);
    edx(0);
    al(from_al() & 1);
    dl(from_al());
    eax(frame.inverse_sine);
    return from_edx() != 0;
}

int rotated_sprite_vertical_u_step(void)
{
    volatile RotatedSpriteFrame frame;
    Dword delta = eax((long)from_eax() >> 16);
    eax(delta * from_ebp());
    ecx(frame.inverse_sine);
    ecx(from_ecx() << 16);
    return from_edx() != 0;
}

int rotated_sprite_vertical_columns_are_solid(void)
{
    volatile RotatedSpriteFrame frame;
    dl((unsigned char)frame.flags.value);
    return edx(dl((unsigned char)from_dl() & 64)) != 0;
}

extern void setupspritevline(Dword palette, Dword height, Dword width_step,
                             Dword u_step, Dword v_step, Dword extra);
#pragma aux setupspritevline parm [eax] [edx] [ebx] [ecx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

extern void msetupspritevline(Dword palette, Dword height, Dword width_step,
                              Dword u_step, Dword v_step, Dword extra);
#pragma aux msetupspritevline parm [eax] [edx] [ebx] [ecx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

extern void tsetupspritevline(Dword palette, Dword height, Dword width_step,
                              Dword u_step, Dword v_step, Dword extra);
#pragma aux tsetupspritevline parm [eax] [edx] [ebx] [ecx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

void rotated_sprite_setup_vertical_solid(void)
{
    volatile RotatedSpriteFrame frame;
    Dword v = esi(frame.inverse_cosine);
    Dword height = edx(from_ebp());
    Dword width = ebx(from_eax());
    edi(0);
    setupspritevline(eax(frame.shade_lookup), height, width, from_ecx(), v, from_edi());
}

void rotated_sprite_setup_vertical_masked(void)
{
    volatile RotatedSpriteFrame frame;
    Dword v = esi(frame.inverse_cosine);
    Dword height = edx(from_ebp());
    Dword width = ebx(from_eax());
    edi(0);
    msetupspritevline(eax(frame.shade_lookup), height, width, from_ecx(), v, from_edi());
}

void rotated_sprite_setup_vertical_translucent(void)
{
    volatile RotatedSpriteFrame frame;
    Dword v = esi(frame.inverse_cosine);
    Dword height = edx(from_ebp());
    Dword width = ebx(from_eax());
    edi(0);
    tsetupspritevline(eax(frame.shade_lookup), height, width, from_ecx(), v, from_edi());
}

int rotated_sprite_uses_reverse_translucency(void)
{
    volatile RotatedSpriteFrame frame;
    al((unsigned char)frame.flags.value);
    return eax(al(from_al() & 0x20)) != 0;
}

extern void settransreverse(void);
#pragma aux settransreverse modify exact [eax ebx ecx edx];
extern void settransnormal(void);
#pragma aux settransnormal modify exact [eax ebx ecx edx];

void rotated_sprite_reverse_translucency(void)
{
    settransreverse();
}

void rotated_sprite_normal_translucency(void)
{
    settransnormal();
}

int rotated_sprite_vertical_bounds(void)
{
    volatile RotatedSpriteFrame frame;
    Dword step = eax(frame.texture_x_step);
    Dword u = ecx(frame.texture_u);
    Dword v = esi(frame.texture_v);
    Dword index, bottom;
    u = ecx(u + step);
    v = esi(v + frame.texture_y_step);
    index = eax(from_ebp() + from_ebp());
    frame.current_y = edx(*(const volatile short *)((const volatile char *)upper_clip_edge + index));
    bottom = edx(*(const volatile short *)((const volatile char *)lower_plane_edge + index));
    frame.texture_u = u;
    frame.previous_top = bottom;
    dl((unsigned char)frame.flags.value);
    frame.texture_v = v;
    return edx(dl((unsigned char)from_dl() & 8)) != 0;
}

int rotated_sprite_vertical_top_clipped(void)
{
    volatile RotatedSpriteFrame frame;
    Dword top = edi(frame.current_y);
    Dword view = eax(*(const volatile short *)((const volatile char *)startumost + from_eax()));
    return (long)view > (long)top;
}

void rotated_sprite_store_vertical_top(void)
{
    volatile RotatedSpriteFrame frame;
    frame.current_y = from_eax();
}

int rotated_sprite_vertical_bottom_clipped(void)
{
    volatile RotatedSpriteFrame frame;
    Dword bottom = edx(frame.previous_top);
    Dword view = eax(startdmost[from_ebp()]);
    return (long)view < (long)bottom;
}

void rotated_sprite_store_vertical_bottom(void)
{
    volatile RotatedSpriteFrame frame;
    frame.previous_top = from_eax();
}

int rotated_sprite_vertical_span_visible(void)
{
    volatile RotatedSpriteFrame frame;
    Dword bottom = eax(frame.previous_top);
    Dword top = ebx(frame.current_y);
    return (long)bottom > (long)top;
}

int rotated_sprite_vertical_top_moved_down(void)
{
    volatile RotatedSpriteFrame frame;
    Dword old_y = ecx(frame.pending_column);
    return (long)eax(eax(from_ebx()) - old_y) > 0;
}

void rotated_sprite_texture_row_step_up(void)
{
    volatile RotatedSpriteFrame frame;
    Dword delta = eax(frame.inverse_sine);
    Dword u = edi(frame.texture_u);
    Dword v = edx(frame.texture_v);
    u = edi(u - delta);
    delta = eax(frame.inverse_cosine);
    frame.pending_column = from_ebx();
    v = edx(v - delta);
    frame.texture_u = u;
    frame.texture_v = v;
}

void rotated_sprite_texture_row_step_down(void)
{
    volatile RotatedSpriteFrame frame;
    Dword delta = eax(frame.inverse_sine);
    Dword u = esi(frame.texture_u);
    Dword v = edi(frame.texture_v);
    u = esi(u + delta);
    delta = eax(frame.inverse_cosine);
    frame.pending_column = from_ebx();
    v = edi(v + delta);
    frame.texture_u = u;
    frame.texture_v = v;
}

void rotated_sprite_texture_row_step_many(void)
{
    volatile RotatedSpriteFrame frame;
    Dword dy = eax(frame.current_y);
    Dword u, v, delta;
    dy = eax(dy - frame.pending_column);
    delta = edx(frame.inverse_sine);
    delta = edx(delta * dy);
    dy = eax(dy * frame.inverse_cosine);
    u = ebx(frame.texture_u);
    u = ebx(u + delta);
    v = esi(frame.texture_v);
    frame.texture_u = u;
    v = esi(v + dy);
    dy = eax(frame.current_y);
    frame.texture_v = v;
    frame.pending_column = dy;
}

extern const volatile Dword ylookup[], chainplace, draw_page_address, page, skip_bank_switch;
extern volatile Dword transarea, use_software_framebuffer;
extern const volatile unsigned char video_backend;

void rotated_sprite_planar_destination(void)
{
    volatile RotatedSpriteFrame frame;
    Dword col = edx(from_ebp());
    Dword row = eax(frame.current_y);
    Dword offset, base;
    col = edx((long)col >> 2);
    offset = ebx(ylookup[row]);
    base = eax(chainplace);
    col = edx(col + offset);
    frame.column_destination = eax(base + col);
}

void rotated_sprite_linear_destination(void)
{
    volatile RotatedSpriteFrame frame;
    Dword row = eax(frame.current_y);
    Dword offset = eax(ylookup[row]);
    Dword base = edx(draw_page_address);
    offset = eax(offset + from_ebp());
    frame.column_destination = edx(base + offset);
}

int rotated_sprite_vertical_draw_arguments(void)
{
    volatile RotatedSpriteFrame frame;
    Dword column, height, last, top, v, v_tile, count, u, source;
    al((unsigned char)frame.flags.value);
    al(from_al() & 1);
    column = esi(frame.texture_u);
    height = edi(frame.tile_height);
    column = esi((long)column >> 16);
    column = esi(column * height);
    last = edx(frame.previous_top);
    top = ecx(frame.current_y);
    v = ebx(frame.texture_v);
    last = edx(last - top);
    eax((unsigned char)from_al());
    frame.drawn_rows = last;
    v_tile = edx(frame.texture_v);
    ebx(v << 16);
    v_tile = edx((long)v_tile >> 16);
    count = ecx(frame.drawn_rows);
    frame.tile_row = v_tile;
    ecx(count + 1);
    v_tile = edi(frame.tile_row);
    u = edx(frame.texture_u);
    column = esi(column + v_tile);
    source = edi(frame.tile_pixels);
    edx(u << 16);
    esi(column + source);
    return from_eax() != 0;
}

int rotated_sprite_vertical_draws_solid(void)
{
    volatile RotatedSpriteFrame frame;
    al((unsigned char)frame.flags.value);
    return eax(al(from_al() & 0x40)) != 0;
}

extern void spritevline(Dword mode, Dword v, Dword count, Dword u, Dword source, Dword dest);
#pragma aux spritevline parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
extern void mspritevline(Dword mode, Dword v, Dword count, Dword u, Dword source, Dword dest);
#pragma aux mspritevline parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
extern void tspritevline(Dword mode, Dword v, Dword count, Dword u, Dword source, Dword dest);
#pragma aux tspritevline parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

void rotated_sprite_draw_vertical_solid(void)
{
    volatile RotatedSpriteFrame frame;
    Dword dest = edi(frame.column_destination);
    spritevline(eax(0), from_ebx(), from_ecx(), from_edx(), from_esi(), dest);
}

void rotated_sprite_draw_vertical_masked(void)
{
    volatile RotatedSpriteFrame frame;
    Dword dest = edi(frame.column_destination);
    mspritevline(from_eax(), from_ebx(), from_ecx(), from_edx(), from_esi(), dest);
}

void rotated_sprite_draw_vertical_translucent(void)
{
    volatile RotatedSpriteFrame frame;
    Dword dest = edi(frame.column_destination);
    tspritevline(eax(0), from_ebx(), from_ecx(), from_edx(), from_esi(), dest);
}

void rotated_sprite_add_translucent_area(void)
{
    volatile RotatedSpriteFrame frame;
    transarea += eax(frame.drawn_rows);
}

int rotated_sprite_restore_bank_is_unlocked(void)
{
    return skip_bank_switch == 0;
}

extern void select_vesa_draw_page(Dword p);
#pragma aux select_vesa_draw_page parm [eax] modify exact [eax ebx ecx edx];

void rotated_sprite_restore_draw_page(void)
{
    volatile RotatedSpriteFrame frame;
    use_software_framebuffer = eax(frame.old_framebuffer);
    select_vesa_draw_page(eax(page));
}
