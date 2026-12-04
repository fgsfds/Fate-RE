/* Scan the clipped sprite edges and bind the tile and palette. */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SpriteWord;
typedef struct {
    unsigned char before_next_x[0x24];
    Dword next_x, before_prev_y, prev_y;
    unsigned char before_angle_basis[0x10];
    Dword sine, cosine, clip_center, tile_width, y, origin_x, zoom;
    Dword shade_lookup, before_max_x, max_x, min_x, before_prev_x, prev_x;
    unsigned char before_tile_pixels[0x30];
    Dword tile_pixels, tile_height, before_next_y, before_next_y2, next_y, before_angle;
    SpriteWord angle;
    unsigned char before_tile[0x14];
    SpriteWord tile;
    signed char shade;
    unsigned char before_palette[3];
    unsigned char palette, before_flags[3];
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
extern short from_bx(void);
extern unsigned char bl(unsigned char), dl(unsigned char), from_bl(void), from_cl(void);
#pragma aux from_bx = "" value [bx] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];

extern const volatile Dword rx1[], ry1[];
extern volatile short upper_clip_edge[], lower_plane_edge[];
extern const volatile Dword waloff[], palookup[];
extern volatile unsigned char walock[], gotpic[];
extern const volatile unsigned char pow2char[];
extern const volatile short numpalookups;

extern void loadtile(Dword tile);
#pragma aux loadtile parm [eax] modify exact [eax ebx ecx edx];

void rotated_sprite_seed_sweep_bounds(void)
{
    volatile RotatedSpriteFrame frame;
    Dword x = eax(rx1[0]);
    frame.min_x = x;
    frame.max_x = x;
    eax(0);
}

int rotated_sprite_edge_is_leftmost(void)
{
    volatile RotatedSpriteFrame frame;
    Dword x = edx(rx1[from_ebp()]);
    Dword min_x = esi(frame.min_x);
    Dword next_x, column;
    frame.prev_x = x;
    next_x = edx(rx1[from_eax()]);
    column = edi(frame.prev_x);
    frame.next_x = next_x;
    x = edx(frame.prev_x);
    edi((long)column >> 16);
    return (long)x < (long)min_x;
}

void rotated_sprite_store_min_x(void)
{
    volatile RotatedSpriteFrame frame;
    frame.min_x = from_edx();
}

int rotated_sprite_edge_is_rightmost(void)
{
    volatile RotatedSpriteFrame frame;
    Dword next = ecx(frame.next_x);
    Dword x = edx(frame.prev_x);
    Dword max_x = ebx(frame.max_x);
    ecx((long)next >> 16);
    return (long)x > (long)max_x;
}

void rotated_sprite_store_max_x(void)
{
    volatile RotatedSpriteFrame frame;
    frame.max_x = from_edx();
}

int rotated_sprite_edge_is_vertical(void)
{
    return from_edi() == from_ecx();
}

void rotated_sprite_edge_slope_inputs(void)
{
    volatile RotatedSpriteFrame frame;
    Dword next_x = ebx(frame.next_x);
    Dword prev_x = esi(frame.prev_x);
    Dword next_y = eax(ry1[from_eax()]);
    Dword prev_y = edx(ry1[from_ebp()]);
    frame.next_y = next_y;
    ebx(next_x - prev_x);
    next_y = eax(next_y - prev_y);
    frame.prev_y = prev_y;
    edx(next_y);
    edx((long)from_edx() >> 16);
    eax(next_y << 16);
}

int rotated_sprite_edge_moves_right(void)
{
    esi(from_eax());
    return (long)from_ecx() > (long)from_edi();
}

void rotated_sprite_upper_edge_inputs(void)
{
    volatile RotatedSpriteFrame frame;
    Dword x = eax(from_edi());
    Dword edge;
    x = eax(x << 16);
    edge = edx(frame.prev_x);
    x = eax(x + 0xffff);
    ebx(from_esi());
    eax(x - edge);
}

void rotated_sprite_upper_edge_span(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = edx(frame.prev_y);
    Dword x = from_edi();
    ecx(from_ecx() - x);
    edx(y + from_eax());
    eax(x + x);
    eax(from_eax() + (Dword)upper_clip_edge);
}

void rotated_sprite_lower_edge_inputs(void)
{
    volatile RotatedSpriteFrame frame;
    Dword x = eax(from_ecx());
    Dword edge;
    x = eax(x << 16);
    edge = ebx(frame.next_x);
    x = eax(x + 0xffff);
    eax(x - edge);
    ebx(from_esi());
}

void rotated_sprite_lower_edge_span(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = edx(frame.next_y);
    Dword x = from_ecx();
    edi(from_edi() - x);
    edx(y + from_eax());
    eax(x + x);
    eax(from_eax() + (Dword)lower_plane_edge);
    ecx(from_edi());
}

void rotated_sprite_store_odd_edge_column(void)
{
    volatile short *dest = (volatile short *)from_eax();
    Dword y = ebx(from_edx());
    y = ebx((long)y >> 16);
    *dest = (short)y;
}

void rotated_sprite_advance_odd_edge_column(void)
{
    edx(from_edx() + from_esi());
    eax(from_eax() + 2);
    ecx(from_ecx() - 1);
}

void rotated_sprite_store_edge_column_pair(void)
{
    Dword lo = ebx(from_edx());
    Dword y = edx(from_edx() + from_esi());
    Dword hi;
    lo = ebx((long)lo >> 16);
    hi = edi(y);
    hi = edi(hi & 0xffff0000);
    edx(y + from_esi());
    lo = ebx(lo + hi);
    *(volatile Dword *)from_eax() = lo;
    eax(from_eax() + 4);
    ecx(from_ecx() - 2);
}

int rotated_sprite_tile_is_resident(void)
{
    volatile RotatedSpriteFrame frame;
    Dword tile = edx(frame.tile.words.low);
    return waloff[tile] != 0;
}

void rotated_sprite_load_tile(void)
{
    loadtile(eax(from_edx()));
}

int rotated_sprite_tile_is_permanent(void)
{
    volatile RotatedSpriteFrame frame;
    Dword tile = eax(frame.tile.words.low);
    ebx(tile);
    return walock[tile] >= 200;
}

#pragma aux rotated_sprite_touch_tile parm [eax] value [eax];
Dword rotated_sprite_touch_tile(Dword tile)
{
    if (walock[tile] < 200)
        walock[tile] = 199;
    return tile;
}

void rotated_sprite_mark_tile_used(void)
{
    Dword row = eax(from_eax() >> 3);
    Dword bit = ebx(from_ebx() & 7);
    dl(gotpic[row]);
    bl(pow2char[bit]);
    gotpic[row] = dl(from_dl() | from_bl());
}

void rotated_sprite_save_tile_pixels(void)
{
    volatile RotatedSpriteFrame frame;
    Dword tile = eax(frame.tile.words.low);
    frame.tile_pixels = eax(waloff[tile]);
}

int rotated_sprite_shade_below_limit(void)
{
    volatile RotatedSpriteFrame frame;
    Dword limit = eax(numpalookups);
    Dword shade = edx(frame.shade);
    limit = eax(limit - 1);
    return (long)shade < (long)limit;
}

void rotated_sprite_use_requested_shade(void)
{
    eax(from_edx());
}

void rotated_sprite_save_palette_lookup(void)
{
    volatile RotatedSpriteFrame frame;
    Dword palette;
    frame.shade = from_al();
    eax(0);
    edx(frame.shade);
    al(frame.palette);
    edx(from_edx() << 8);
    palette = eax(palookup[from_eax()]);
    ebx(frame.zoom);
    palette = eax(palette + from_edx());
    edx(1);
    frame.shade_lookup = palette;
    eax(0);
}
