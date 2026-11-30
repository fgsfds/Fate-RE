/* Advance and flush rotated sprite spans. */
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
    Dword texture_column, before_texture_row, texture_row;
    unsigned char before_bottom_edge[8];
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
extern unsigned char cl(unsigned char), dl(unsigned char);
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];

extern const volatile Dword draw_page_address, ylookup[];
extern volatile Dword lastx[];
extern const volatile short upper_clip_edge[], startumost[];

int rotated_sprite_scanline_before_top(void)
{
    volatile RotatedSpriteFrame frame;
    return (long)eax(frame.current_y) < (long)frame.top_edge;
}

int rotated_sprite_increment_top_row(void)
{
    volatile RotatedSpriteFrame frame;
    Dword row = ebx(from_eax() + 1);
    frame.current_y = row;
    return (frame.current_y & 31) == 0;
}

int rotated_sprite_prepare_top_span(void)
{
    volatile RotatedSpriteFrame frame;
    Dword v = from_edx();
    Dword y, tex, tile_address;
    eax(v);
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

extern void draw_sprite_horizontal_reverse(Dword count, Dword tile, Dword flags,
                                          Dword u, Dword v, Dword destination);
#pragma aux draw_sprite_horizontal_reverse parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

void rotated_sprite_draw_reverse_generic_span(void)
{
    Dword row = from_eax();
    Dword framebuffer = edx(draw_page_address);
    Dword dest = edi(*(const volatile Dword *)((const volatile char *)ylookup + row));
    Dword left = ecx(*(const volatile Dword *)((const volatile char *)lastx + row));
    Dword right = from_ebp();
    Dword length;
    dest = edi(dest + right);
    length = eax(right);
    dest = edi(dest + framebuffer);
    length = eax(length - left);
    edx(right);
    ecx(0);
    edx(from_edx() ^ right);
    draw_sprite_horizontal_reverse(length, from_ebx(), from_ecx(), from_edx(), from_esi(), dest);
}

int rotated_sprite_needs_top_edge_records(void)
{
    volatile RotatedSpriteFrame frame;
    Dword top = esi(frame.top_edge);
    return (long)eax(frame.current_y) > (long)top;
}

void rotated_sprite_record_top_edge_row(void)
{
    volatile RotatedSpriteFrame frame;
    Dword row = from_eax();
    Dword next = edi(row - 1);
    lastx[row] = from_ebp();
    frame.current_y = next;
}

int rotated_sprite_needs_bottom_edge_records(void)
{
    volatile RotatedSpriteFrame frame;
    Dword bottom = esi(frame.bottom_edge);
    return (long)eax(frame.previous_top) < (long)bottom;
}

void rotated_sprite_record_bottom_edge_row(void)
{
    volatile RotatedSpriteFrame frame;
    Dword row = from_eax();
    Dword next = edi(row + 1);
    lastx[row] = from_ebp();
    frame.previous_top = next;
}

int rotated_sprite_has_closed_rows(void)
{
    volatile RotatedSpriteFrame frame;
    Dword stop = eax(frame.previous_top);
    Dword row = ebx(frame.current_y);
    return (long)eax(stop - 1) > (long)row;
}

int rotated_sprite_increment_closed_row(void)
{
    volatile RotatedSpriteFrame frame;
    Dword row = eax(from_ebx() + 1);
    frame.current_y = row;
    return (frame.current_y & 31) == 0;
}

int rotated_sprite_prepare_closed_span(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = eax(frame.current_y);
    Dword du, u, v, row, tile;
    y = eax(y - frame.pending_column);
    du = edx(frame.inverse_sine);
    du = edx(du * y);
    y = eax(y * frame.inverse_cosine);
    u = ebx(frame.texture_u);
    u = ebx(u + du);
    frame.texture_u = u;
    u = ebx((long)u >> 16);
    ebx(u * frame.tile_height);
    u = edx(frame.texture_u);
    v = esi(frame.texture_v);
    edx(u << 16);
    v = esi(v + y);
    y = eax(frame.current_y);
    frame.texture_v = v;
    row = ecx(v);
    frame.pending_column = y;
    row = ecx((long)row >> 16);
    esi(v << 16);
    al((unsigned char)frame.flags.value);
    ebx(from_ebx() + row);
    al(from_al() & 64);
    tile = ecx(frame.tile_pixels);
    edi((unsigned char)from_al());
    y = eax(frame.current_y);
    ebx(from_ebx() + tile);
    eax(y << 2);
    return from_edi() != 0;
}

void rotated_sprite_advance_last_column(void)
{
    volatile RotatedSpriteFrame frame;
    Dword step = eax(frame.texture_x_step);
    Dword u = esi(frame.texture_u);
    Dword v = edi(frame.texture_v);
    u = esi(u + step);
    v = edi(v + frame.texture_y_step);
    frame.texture_u = u;
    frame.texture_v = v;
}

int rotated_sprite_sample_next_top(void)
{
    volatile RotatedSpriteFrame frame;
    Dword x = eax(from_ebp() + from_ebp());
    Dword top = edx(*(const volatile short *)((const volatile char *)upper_clip_edge + x + 2));
    frame.current_y = top;
    dl((unsigned char)frame.flags.value);
    return edx(dl((unsigned char)from_dl() & 8)) != 0;
}

int rotated_sprite_clip_next_top(void)
{
    volatile RotatedSpriteFrame frame;
    Dword current = ecx(frame.current_y);
    Dword top = eax(*(const volatile short *)((const volatile char *)startumost + from_eax() + 2));
    return (long)top > (long)current;
}

void rotated_sprite_update_next_current_y(void)
{
    volatile RotatedSpriteFrame frame;
    frame.current_y = from_eax();
}

void rotated_sprite_update_previous_top(void)
{
    volatile RotatedSpriteFrame frame;
    frame.previous_top = eax(frame.current_y);
}

void rotated_sprite_advance_column_uv(void)
{
    volatile RotatedSpriteFrame frame;
    Dword step = eax(frame.texture_x_step);
    Dword u = edx(frame.texture_u);
    Dword v = ebx(frame.texture_v);
    u = edx(u + step);
    step = eax(frame.texture_y_step);
    v = ebx(v + step);
    frame.texture_u = u;
    frame.texture_v = v;
}
