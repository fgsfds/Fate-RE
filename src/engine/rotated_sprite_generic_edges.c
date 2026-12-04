/* Clip rotated sprite rows and prepare span texture coordinates. */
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
    Dword shade_lookup, unused60, max_x, min_x, unused6c, first_column, unused74, texture_x_step;
    Dword texture_column, texture_row;
    unsigned char before_bottom_edge[0xc];
    Dword bottom_edge, before_top_edge, top_edge, before_inverse_sine;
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

int rotated_sprite_initial_top_from_polygon(void)
{
    volatile RotatedSpriteFrame frame;
    Dword x = edx(frame.first_column);
    x = edx(x + from_edx());
    frame.current_y = eax(*(const volatile short *)((const volatile char *)upper_clip_edge + x));
    al((unsigned char)frame.flags.value);
    return eax(al(from_al() & 8)) != 0;
}

int rotated_sprite_initial_top_is_clipped(void)
{
    volatile RotatedSpriteFrame frame;
    Dword top = eax(*(const volatile short *)((const volatile char *)startumost + from_edx()));
    return (long)top > (long)frame.current_y;
}

void rotated_sprite_store_initial_top(void)
{
    volatile RotatedSpriteFrame frame;
    frame.current_y = from_eax();
}

void rotated_sprite_save_initial_top(void)
{
    volatile RotatedSpriteFrame frame;
    frame.previous_top = eax(frame.current_y);
}

int rotated_sprite_get_column_bounds(void)
{
    volatile RotatedSpriteFrame frame;
    Dword index = eax(from_ebp() + from_ebp());
    Dword top = edx(*(const volatile short *)((const volatile char *)upper_clip_edge + index));
    top = edx(top - 1);
    frame.top_edge = top;
    frame.bottom_edge = edx(*(const volatile short *)((const volatile char *)lower_plane_edge + index));
    dl((unsigned char)frame.flags.value);
    dl(from_dl() & 8);
    return edx(from_dl()) != 0;
}

int rotated_sprite_clip_column_top(void)
{
    volatile RotatedSpriteFrame frame;
    Dword top = eax(*(const volatile short *)((const volatile char *)startumost + from_eax()));
    Dword edge = ecx(frame.top_edge);
    top = eax(top - 1);
    return (long)top > (long)edge;
}

void rotated_sprite_store_clipped_top(void)
{
    volatile RotatedSpriteFrame frame;
    frame.top_edge = from_eax();
}

int rotated_sprite_clip_column_bottom(void)
{
    volatile RotatedSpriteFrame frame;
    Dword edge = esi(frame.bottom_edge);
    Dword bottom = eax(startdmost[from_ebp()]);
    return (long)bottom < (long)edge;
}

void rotated_sprite_store_clipped_bottom(void)
{
    volatile RotatedSpriteFrame frame;
    frame.bottom_edge = from_eax();
}

int rotated_sprite_has_visible_column(void)
{
    volatile RotatedSpriteFrame frame;
    Dword bottom = eax(frame.bottom_edge);
    Dword top = edi(frame.top_edge);
    bottom = eax(bottom - 1);
    return (long)bottom > (long)top;
}

int rotated_sprite_top_moved_up(void)
{
    volatile RotatedSpriteFrame frame;
    return (long)from_edi() < (long)frame.previous_top;
}

int rotated_sprite_rows_above_new_top(void)
{
    volatile RotatedSpriteFrame frame;
    Dword stop = eax(frame.previous_top);
    Dword current = edx(frame.current_y);
    stop = eax(stop - 1);
    return (long)stop > (long)current;
}

int rotated_sprite_advance_row_timer_due(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = ebx(from_edx() + 1);
    frame.current_y = y;
    return (frame.current_y & 31) == 0;
}

void rotated_sprite_row_texture_inputs(void)
{
    volatile RotatedSpriteFrame frame;
    Dword delta = eax(frame.current_y);
    Dword previous = ecx(frame.pending_column);
    Dword dx = edx(frame.inverse_sine);
    Dword x, tile_col;
    delta = eax(delta - previous);
    dx = edx(dx * delta);
    delta = eax(delta * frame.inverse_cosine);
    x = esi(frame.texture_u);
    x = esi(x + dx);
    tile_col = ebx(x);
    tile_col = ebx((long)tile_col >> 16);
    ebx(tile_col * frame.tile_height);
}

void rotated_sprite_advance_texture_row(void)
{
    volatile RotatedSpriteFrame frame;
    Dword v = edx(frame.texture_v);
    Dword y;
    ecx(0);
    v = edx(v + from_eax());
    y = eax(frame.current_y);
    frame.texture_u = from_esi();
    frame.pending_column = y;
    al((unsigned char)frame.flags.value);
    frame.texture_v = v;
}

int rotated_sprite_prepare_span_texture(void)
{
    volatile RotatedSpriteFrame frame;
    Dword v = esi(from_edx());
    Dword y, tex, tile_address;
    eax(from_edx());
    esi(v << 16);
    y = eax((long)from_eax() >> 16);
    tex = edx(frame.texture_u);
    frame.texture_row = y;
    edx(tex << 16);
    y = edi(frame.texture_row);
    eax(frame.current_y);
    ebx(from_ebx() + y);
    tile_address = edi(frame.tile_pixels);
    eax(from_eax() << 2);
    ebx(from_ebx() + tile_address);
    return from_ecx() != 0;
}

extern const volatile Dword draw_page_address, ylookup[], lastx[];
extern unsigned char cl(unsigned char);
#pragma aux cl = "" parm [cl] value [cl] modify exact [];

extern void draw_sprite_horizontal_unrolled(Dword length, Dword tile, Dword flags,
                                           Dword u, Dword v, Dword destination);
#pragma aux draw_sprite_horizontal_unrolled parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

extern void draw_sprite_horizontal_masked(Dword length, Dword tile, Dword flags,
                                         Dword u, Dword v, Dword destination);
#pragma aux draw_sprite_horizontal_masked parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

void rotated_sprite_draw_generic_opaque_span(void)
{
    Dword row = from_eax();
    Dword destination = edi(*(const volatile Dword *)((const volatile char *)ylookup + row));
    Dword page = ecx(draw_page_address);
    Dword edge = from_ebp();
    Dword length;
    destination = edi(destination + edge);
    destination = edi(destination + page);
    length = ecx(edge);
    length = ecx(length - *(const volatile Dword *)((const volatile char *)lastx + row));
    draw_sprite_horizontal_unrolled(eax(length), from_ebx(), ecx(0), from_edx(),
                                    from_esi(), destination);
}

void rotated_sprite_draw_generic_masked_span(void)
{
    Dword row = from_eax();
    Dword destination = edi(*(const volatile Dword *)((const volatile char *)ylookup + row));
    Dword page = ecx(draw_page_address);
    Dword edge = from_ebp();
    Dword length;
    destination = edi(destination + edge);
    destination = edi(destination + page);
    length = ecx(edge);
    length = ecx(length - *(const volatile Dword *)((const volatile char *)lastx + row));
    draw_sprite_horizontal_masked(eax(length), from_ebx(), ecx(0), from_edx(),
                                  from_esi(), destination);
}

int rotated_sprite_has_rows_below_column(void)
{
    volatile RotatedSpriteFrame frame;
    frame.current_y = eax(frame.top_edge);
    return (long)eax(frame.previous_top) > (long)frame.bottom_edge;
}

int rotated_sprite_retreat_row_timer_due(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = edi(from_eax() - 1);
    frame.previous_top = y;
    return (frame.previous_top & 31) == 0;
}

void rotated_sprite_reverse_row_texture(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = eax(frame.previous_top);
    Dword u_delta, v, u;
    y = eax(y - frame.pending_column);
    u_delta = edx(frame.inverse_sine);
    u_delta = edx(u_delta * y);
    y = eax(y * frame.inverse_cosine);
    v = esi(frame.texture_v);
    u = ebx(frame.texture_u);
    esi(v + y);
    y = eax(frame.previous_top);
    u = ebx(u + u_delta);
    frame.pending_column = y;
    al((unsigned char)frame.flags.value);
    ecx(0);
    al(from_al() & 64);
    frame.texture_u = u;
    cl(from_al());
}

int rotated_sprite_prepare_reverse_span(void)
{
    volatile RotatedSpriteFrame frame;
    Dword u = eax(frame.texture_u);
    Dword v = from_esi();
    Dword column;
    u = eax((long)u >> 16);
    frame.texture_column = u;
    column = edi(frame.texture_column);
    column = edi(column * frame.tile_height);
    edx(frame.texture_u);
    edx(from_edx() << 16);
    ebx(v);
    frame.texture_v = v;
    ebx((long)from_ebx() >> 16);
    esi(v << 16);
    eax(frame.previous_top);
    ebx(from_ebx() + column);
    edi(frame.tile_pixels);
    eax(from_eax() << 2);
    ebx(from_ebx() + from_edi());
    return from_ecx() != 0;
}
