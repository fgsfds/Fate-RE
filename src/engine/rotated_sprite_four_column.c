/* Prepare one group of four rotated sprite columns. */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SpriteWord;
typedef struct {
    Dword lane_last[4], lane_top[4];
    Dword texture_y_step, end_column, texture_v;
    Dword current_y, before_first_y;
    Dword first_y, first_x, old_framebuffer;
    Dword sine, cosine, clip_center, tile_width, y, origin_x, zoom;
    Dword shade_lookup, tile_row, max_x, min_x, drawn_rows, first_column, unused74, texture_x_step;
    Dword texture_column, before_texture_row, texture_row;
    Dword common_bottom, common_top;
    Dword bottom_edge, column_destination, top_edge, before_inverse_sine;
    Dword inverse_sine, tile_pixels, tile_height, inverse_cosine;
    Dword pending_column, previous_top, texture_u;
    SpriteWord angle;
    unsigned char empty_columns, before_tile[0x13];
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
extern unsigned char bl(unsigned char), dl(unsigned char), from_bl(void);
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];

extern const volatile short upper_clip_edge[], lower_plane_edge[], startumost[], startdmost[];
extern const volatile unsigned char pow2char[];
extern volatile Dword raster_texture_offset[], raster_position[];
extern const volatile Dword draw_page_address;

int rotated_sprite_group_has_four_columns(void)
{
    volatile RotatedSpriteFrame frame;
    Dword count;
    frame.empty_columns = 15;
    count = eax(from_ecx());
    count = eax(count - from_ebp());
    return (long)count >= 4;
}

Dword rotated_sprite_group_width_four(void)
{
    return 4;
}

void rotated_sprite_group_begin(void)
{
    edi(from_eax());
    ecx(0);
}

int rotated_sprite_group_lane_bounds(void)
{
    volatile RotatedSpriteFrame frame;
    Dword dx = eax(frame.texture_x_step);
    Dword u = edx(frame.texture_u);
    Dword col, bottom;
    u = edx(u + dx);
    col = eax(from_ecx() + from_ebp());
    col = eax(col + from_eax());
    frame.texture_u = u;
    frame.current_y = edx(*(const volatile short *)((const volatile char *)upper_clip_edge + col));
    bottom = edx(*(const volatile short *)((const volatile char *)lower_plane_edge + col));
    frame.previous_top = bottom;
    dl((unsigned char)frame.flags.value);
    return edx(dl(from_dl() & 8)) != 0;
}

int rotated_sprite_group_lane_top_clipped(void)
{
    volatile RotatedSpriteFrame frame;
    Dword top = ebx(frame.current_y);
    Dword view = eax(*(const volatile short *)((const volatile char *)startumost + from_eax()));
    return (long)view > (long)top;
}

void rotated_sprite_group_store_lane_top(void)
{
    volatile RotatedSpriteFrame frame;
    frame.current_y = from_eax();
}

int rotated_sprite_group_lane_bottom_clipped(void)
{
    volatile RotatedSpriteFrame frame;
    Dword index = eax(from_ecx() + from_ebp());
    Dword bottom = esi(frame.previous_top);
    Dword view = eax(startdmost[index]);
    return (long)view < (long)bottom;
}

void rotated_sprite_group_store_lane_bottom(void)
{
    volatile RotatedSpriteFrame frame;
    frame.previous_top = from_eax();
}

int rotated_sprite_group_lane_is_drawable(void)
{
    volatile RotatedSpriteFrame frame;
    Dword bottom = eax(frame.previous_top);
    Dword top = edx(frame.current_y);
    return (long)bottom > (long)top;
}

void rotated_sprite_group_emit_lane(void)
{
    volatile RotatedSpriteFrame frame;
    Dword prior = ebx(frame.pending_column);
    Dword step = eax(from_edx());
    Dword dv = esi(frame.inverse_cosine);
    Dword v, u, height, base, top, bottom;
    unsigned char used;
    step = eax(step - prior);
    step = eax(step * dv);
    v = edx(frame.texture_v);
    v = edx(v + step);
    top = eax(frame.current_y);
    frame.pending_column = top;
    u = eax(frame.texture_u);
    height = ebx(frame.tile_height);
    u = eax((long)u >> 16);
    u = eax(u * height);
    frame.texture_v = v;
    base = edx(frame.tile_pixels);
    base = edx(base + u);
    bl(frame.empty_columns);
    raster_texture_offset[from_ecx()] = base;
    v = edx(frame.texture_v);
    al(pow2char[from_ecx()]);
    raster_position[from_ecx()] = v;
    top = edx(frame.current_y);
    al((unsigned char)~from_al());
    frame.lane_top[from_ecx()] = top;
    bottom = edx(frame.previous_top);
    used = bl(from_bl() & from_al());
    bottom = edx(bottom - 1);
    frame.empty_columns = used;
    frame.lane_last[from_ecx()] = bottom;
}

void rotated_sprite_group_framebuffer(void)
{
    volatile RotatedSpriteFrame frame;
    Dword base = eax(draw_page_address);
    base = eax(base + from_ebp());
    esi(frame.lane_top[3]);
    frame.column_destination = base;
}

int rotated_sprite_group_has_solid_spans(void)
{
    volatile RotatedSpriteFrame frame;
    Dword top, first;
    al((unsigned char)frame.flags.value);
    top = ebx(frame.common_top);
    first = esi(frame.lane_top[0]);
    frame.common_bottom = from_ecx();
    edx(0);
    al(from_al() & 64);
    top = ebx(top - first);
    dl(from_al());
    first = eax(first);
    ebx(top - 1);
    eax(first << 2);
    return from_edx() != 0;
}

extern const volatile Dword ylookup[], raster_group_palettes[], raster_increment[];
extern void prevlineasm1(Dword step, Dword palette, Dword count, Dword position,
                         Dword tile, Dword destination);
#pragma aux prevlineasm1 parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

int rotated_sprite_lane_0_empty(void)
{
    volatile RotatedSpriteFrame frame;
    al(frame.empty_columns);
    return eax(al(from_al() & 1)) != 0;
}

void rotated_sprite_draw_lane_0_prefix(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = eax(frame.lane_top[0]);
    Dword base = edx(frame.column_destination);
    Dword count = ecx(frame.lane_last[0]);
    Dword tile = esi(raster_texture_offset[0]);
    Dword palette = ebx(raster_group_palettes[0]);
    Dword dest = edi(ylookup[y]);
    Dword step, pos;
    count = ecx(count - y);
    step = eax(raster_increment[0]);
    dest = edi(dest + base);
    pos = edx(raster_position[0]);
    prevlineasm1(step, palette, count, pos, tile, dest);
}

int rotated_sprite_lane_1_empty(void)
{
    volatile RotatedSpriteFrame frame;
    al(frame.empty_columns);
    return eax(al(from_al() & 2)) != 0;
}

void rotated_sprite_draw_lane_1_prefix(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = eax(frame.lane_top[1]);
    Dword base = ecx(frame.column_destination);
    Dword tile = esi(raster_texture_offset[1]);
    Dword pos = edx(raster_position[1]);
    Dword dest = edi(ylookup[y]);
    Dword palette = ebx(raster_group_palettes[1]);
    Dword count, step;
    dest = edi(dest + base);
    count = ecx(frame.lane_last[1]);
    dest = edi(dest + 1);
    count = ecx(count - y);
    step = eax(raster_increment[1]);
    prevlineasm1(step, palette, count, pos, tile, dest);
}

int rotated_sprite_lane_2_empty(void)
{
    volatile RotatedSpriteFrame frame;
    al(frame.empty_columns);
    return eax(al(from_al() & 4)) != 0;
}

void rotated_sprite_draw_lane_2_prefix(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = eax(frame.lane_top[2]);
    Dword base = edx(frame.column_destination);
    Dword count = ecx(frame.lane_last[2]);
    Dword tile = esi(raster_texture_offset[2]);
    Dword palette = ebx(raster_group_palettes[2]);
    Dword dest = edi(ylookup[y]);
    Dword step, pos;
    count = ecx(count - y);
    step = eax(raster_increment[2]);
    dest = edi(dest + base);
    pos = edx(raster_position[2]);
    dest = edi(dest + 2);
    prevlineasm1(step, palette, count, pos, tile, dest);
}

int rotated_sprite_lane_3_empty(void)
{
    volatile RotatedSpriteFrame frame;
    al(frame.empty_columns);
    return eax(al(from_al() & 8)) != 0;
}

void rotated_sprite_draw_lane_3_prefix(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = eax(frame.lane_top[3]);
    Dword base = ecx(frame.column_destination);
    Dword tile = esi(raster_texture_offset[3]);
    Dword pos = edx(raster_position[3]);
    Dword dest = edi(ylookup[y]);
    Dword palette = ebx(raster_group_palettes[3]);
    Dword count, step;
    dest = edi(dest + base);
    count = ecx(frame.lane_last[3]);
    dest = edi(dest + 3);
    count = ecx(count - y);
    step = eax(raster_increment[3]);
    prevlineasm1(step, palette, count, pos, tile, dest);
}

int rotated_sprite_group_third_top_exceeds_fourth(void)
{
    volatile RotatedSpriteFrame frame;
    return (long)eax(frame.lane_top[2]) > (long)from_esi();
}

void rotated_sprite_group_take_third_top(void)
{
    edx(from_eax());
}

void rotated_sprite_group_take_fourth_top(void)
{
    edx(from_esi());
}

int rotated_sprite_group_first_top_exceeds_second(void)
{
    volatile RotatedSpriteFrame frame;
    Dword first = eax(frame.lane_top[0]);
    Dword second = edi(frame.lane_top[1]);
    return (long)first > (long)second;
}

int rotated_sprite_group_compare_left_top(void)
{
    volatile RotatedSpriteFrame frame;
    Dword first = eax(frame.lane_top[0]);
    Dword second = ebx(frame.lane_top[1]);
    return (long)first > (long)second;
}

int rotated_sprite_group_compare_right_top(void)
{
    volatile RotatedSpriteFrame frame;
    Dword third = eax(frame.lane_top[2]);
    Dword fourth = edx(frame.lane_top[3]);
    return (long)third > (long)fourth;
}

int rotated_sprite_group_third_bottom_below_fourth(void)
{
    volatile RotatedSpriteFrame frame;
    Dword fourth = ecx(frame.lane_last[3]);
    frame.common_top = from_eax();
    return (long)eax(frame.lane_last[2]) < (long)fourth;
}

int rotated_sprite_group_first_bottom_below_second(void)
{
    volatile RotatedSpriteFrame frame;
    Dword first = eax(frame.lane_last[0]);
    Dword second = esi(frame.lane_last[1]);
    return (long)first < (long)second;
}

int rotated_sprite_group_compare_left_bottom(void)
{
    volatile RotatedSpriteFrame frame;
    Dword first = eax(frame.lane_last[0]);
    Dword second = edx(frame.lane_last[1]);
    return (long)first < (long)second;
}

int rotated_sprite_group_compare_right_bottom(void)
{
    volatile RotatedSpriteFrame frame;
    Dword third = eax(frame.lane_last[2]);
    Dword fourth = edi(frame.lane_last[3]);
    return (long)third < (long)fourth;
}

extern void mvlineasm1(Dword step, Dword palette, Dword count, Dword position,
                         Dword tile, Dword destination);
#pragma aux mvlineasm1 parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

void rotated_sprite_draw_masked_lane_0_prefix(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = eax(frame.lane_top[0]);
    Dword base = edx(frame.column_destination);
    Dword count = ecx(frame.lane_last[0]);
    Dword tile = esi(raster_texture_offset[0]);
    Dword palette = ebx(raster_group_palettes[0]);
    Dword dest = edi(ylookup[y]);
    Dword step, pos;
    count = ecx(count - y);
    step = eax(raster_increment[0]);
    dest = edi(dest + base);
    pos = edx(raster_position[0]);
    mvlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_draw_masked_lane_1_prefix(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = eax(frame.lane_top[1]);
    Dword base = ecx(frame.column_destination);
    Dword tile = esi(raster_texture_offset[1]);
    Dword pos = edx(raster_position[1]);
    Dword dest = edi(ylookup[y]);
    Dword palette = ebx(raster_group_palettes[1]);
    Dword count, step;
    dest = edi(dest + base);
    count = ecx(frame.lane_last[1]);
    dest = edi(dest + 1);
    count = ecx(count - y);
    step = eax(raster_increment[1]);
    mvlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_draw_masked_lane_2_prefix(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = eax(frame.lane_top[2]);
    Dword base = edx(frame.column_destination);
    Dword count = ecx(frame.lane_last[2]);
    Dword tile = esi(raster_texture_offset[2]);
    Dword palette = ebx(raster_group_palettes[2]);
    Dword dest = edi(ylookup[y]);
    Dword step, pos;
    count = ecx(count - y);
    step = eax(raster_increment[2]);
    dest = edi(dest + base);
    pos = edx(raster_position[2]);
    dest = edi(dest + 2);
    mvlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_draw_masked_lane_3_prefix(void)
{
    volatile RotatedSpriteFrame frame;
    Dword y = eax(frame.lane_top[3]);
    Dword base = ecx(frame.column_destination);
    Dword tile = esi(raster_texture_offset[3]);
    Dword pos = edx(raster_position[3]);
    Dword dest = edi(ylookup[y]);
    Dword palette = ebx(raster_group_palettes[3]);
    Dword count, step;
    dest = edi(dest + base);
    count = ecx(frame.lane_last[3]);
    dest = edi(dest + 3);
    count = ecx(count - y);
    step = eax(raster_increment[3]);
    mvlineasm1(step, palette, count, pos, tile, dest);
}
