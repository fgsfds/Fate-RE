/* Render the common and per-lane portions of four rotated sprite columns. */
typedef unsigned long Dword;
typedef union {
    Dword value;
    struct { short low, high; } words;
} SpriteWord;
typedef struct {
    Dword lane_last[4], lane_top[4];
    Dword texture_y_step, end_column, texture_v;
    Dword current_y, scratch_step;
    Dword first_y, first_x, old_framebuffer;
    Dword sine, cosine, clip_center, tile_width, y, origin_x, zoom;
    Dword shade_lookup, tile_row, max_x, min_x, drawn_rows, first_column, tail_destination, texture_x_step;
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
extern const volatile Dword ylookup[], raster_group_palettes[], raster_increment[], raster_texture_offset[];
extern volatile Dword raster_position[];

int rotated_sprite_solid_lane_zero_needs_prefix(void)
{
    return (long)from_edx() > (long)from_esi();
}

int rotated_sprite_masked_lane_zero_needs_prefix(void)
{
    return (long)from_edi() > (long)from_esi();
}

int rotated_sprite_has_common_span(void)
{
    volatile RotatedSpriteFrame frame;
    Dword bottom = eax(frame.common_bottom);
    Dword top = edx(frame.common_top);
    return (long)bottom >= (long)top;
}

void rotated_sprite_prepare_suffixes(void)
{
    volatile RotatedSpriteFrame frame;
    Dword row = eax(frame.common_bottom);
    Dword dest = edx(frame.column_destination);
    dest = edx(dest + ylookup[row + 1]);
    eax(frame.lane_last[0]);
    frame.tail_destination = dest;
}

int rotated_sprite_lane_zero_needs_suffix(void)
{
    volatile RotatedSpriteFrame frame;
    return (long)from_eax() > (long)frame.common_bottom;
}

int rotated_sprite_lane_1_needs_prefix(void)
{
    volatile RotatedSpriteFrame frame;
    Dword top = eax(frame.common_top);
    Dword lane_top = edi(frame.lane_top[1]);
    return (long)top > (long)lane_top;
}

int rotated_sprite_lane_1_needs_suffix(void)
{
    volatile RotatedSpriteFrame frame;
    return (long)eax(frame.lane_last[1]) > (long)frame.common_bottom;
}

int rotated_sprite_lane_2_needs_prefix(void)
{
    volatile RotatedSpriteFrame frame;
    Dword top = eax(frame.common_top);
    Dword lane_top = ecx(frame.lane_top[2]);
    return (long)top > (long)lane_top;
}

int rotated_sprite_lane_2_needs_suffix(void)
{
    volatile RotatedSpriteFrame frame;
    return (long)eax(frame.lane_last[2]) > (long)frame.common_bottom;
}

int rotated_sprite_lane_3_needs_prefix(void)
{
    volatile RotatedSpriteFrame frame;
    Dword top = eax(frame.common_top);
    Dword lane_top = edx(frame.lane_top[3]);
    return (long)top > (long)lane_top;
}

int rotated_sprite_lane_3_needs_suffix(void)
{
    volatile RotatedSpriteFrame frame;
    return (long)eax(frame.lane_last[3]) > (long)frame.common_bottom;
}

extern Dword prevlineasm1(Dword step, Dword palette, Dword count, Dword position,
                         Dword tile, Dword destination);
#pragma aux prevlineasm1 parm [eax] [ebx] [ecx] [edx] [esi] [edi] value [eax] modify exact [eax ebx ecx edx esi edi];
extern void vlineasm4(Dword count, Dword destination);
#pragma aux vlineasm4 parm [ecx] [edi] modify exact [eax ebx ecx edx esi edi];

void rotated_sprite_solid_lane_0_above_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword base = esi(frame.column_destination);
    Dword pos = edx(raster_position[0]);
    Dword step = ecx(raster_increment[0]);
    Dword dest = edi(*(const volatile Dword *)((const volatile char *)ylookup + from_eax()));
    Dword palette = eax(raster_group_palettes[0]);
    Dword count, tile;
    frame.scratch_step = step;
    dest = edi(dest + base);
    tile = esi(raster_texture_offset[0]);
    count = ecx(from_ebx());
    palette = ebx(palette);
    step = eax(frame.scratch_step);
    raster_position[0] = prevlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_solid_lane_0_below_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword last = from_eax();
    Dword bottom = ebx(frame.common_bottom);
    Dword dest = edi(frame.tail_destination);
    Dword tile = esi(raster_texture_offset[0]);
    Dword pos = edx(raster_position[0]);
    Dword count = ecx(last);
    Dword step = eax(raster_increment[0]);
    Dword palette;
    count = ecx(count - bottom);
    palette = ebx(raster_group_palettes[0]);
    count = ecx(count - 1);
    prevlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_solid_lane_1_above_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword base = eax(frame.column_destination);
    Dword count = ecx(frame.common_top);
    Dword row = ebx(frame.lane_top[1]);
    Dword tile = esi(raster_texture_offset[1]);
    Dword dest = edi(ylookup[from_edi()]);
    Dword pos = edx(raster_position[1]);
    Dword palette, step;
    dest = edi(dest + base);
    count = ecx(count - row);
    palette = ebx(raster_group_palettes[1]);
    step = eax(raster_increment[1]);
    dest = edi(dest + 1);
    count = ecx(count - 1);
    raster_position[1] = prevlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_solid_lane_1_below_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword last = from_eax();
    Dword dest = edi(frame.tail_destination);
    Dword tile = esi(raster_texture_offset[1]);
    Dword pos = edx(raster_position[1]);
    Dword palette = ebx(raster_group_palettes[1]);
    Dword count = ecx(last);
    Dword bottom = eax(frame.common_bottom);
    Dword step;
    dest = edi(dest + 1);
    count = ecx(count - bottom);
    step = eax(raster_increment[1]);
    count = ecx(count - 1);
    prevlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_solid_lane_2_above_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword base = esi(frame.column_destination);
    Dword pos = edx(raster_position[2]);
    Dword palette = ebx(raster_group_palettes[2]);
    Dword row = eax(from_ecx());
    Dword dest = edi(ylookup[from_ecx()]);
    Dword count = ecx(frame.common_top);
    Dword tile, step;
    dest = edi(dest + base);
    tile = esi(raster_texture_offset[2]);
    dest = edi(dest + 2);
    count = ecx(count - row);
    step = eax(raster_increment[2]);
    count = ecx(count - 1);
    raster_position[2] = prevlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_solid_lane_2_below_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword last = from_eax();
    Dword dest = edi(frame.tail_destination);
    Dword bottom = ebx(frame.common_bottom);
    Dword tile = esi(raster_texture_offset[2]);
    Dword pos = edx(raster_position[2]);
    Dword count = ecx(last);
    Dword step = eax(raster_increment[2]);
    Dword palette;
    dest = edi(dest + 2);
    count = ecx(count - bottom);
    palette = ebx(raster_group_palettes[2]);
    count = ecx(count - 1);
    prevlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_solid_lane_3_above_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword base = ebx(frame.column_destination);
    Dword count = ecx(frame.common_top);
    Dword tile = esi(raster_texture_offset[3]);
    Dword row = eax(from_edx());
    Dword dest = edi(ylookup[from_edx()]);
    Dword pos = edx(raster_position[3]);
    Dword step, palette;
    dest = edi(dest + base);
    count = ecx(count - row);
    palette = ebx(raster_group_palettes[3]);
    step = eax(raster_increment[3]);
    dest = edi(dest + 3);
    count = ecx(count - 1);
    raster_position[3] = prevlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_solid_lane_3_below_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword last = from_eax();
    Dword dest = edi(frame.tail_destination);
    Dword tile = esi(raster_texture_offset[3]);
    Dword pos = edx(raster_position[3]);
    Dword palette = ebx(raster_group_palettes[3]);
    Dword count = ecx(last);
    Dword bottom = eax(frame.common_bottom);
    Dword step;
    dest = edi(dest + 3);
    count = ecx(count - bottom);
    step = eax(raster_increment[3]);
    count = ecx(count - 1);
    prevlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_solid_common_span(void)
{
    volatile RotatedSpriteFrame frame;
    Dword base = ebx(frame.column_destination);
    Dword count = ecx(from_eax());
    Dword dest = edi(ylookup[from_edx()]);
    count = ecx(count - from_edx());
    dest = edi(dest + base);
    count = ecx(count + 1);
    vlineasm4(count, dest);
}

extern Dword mvlineasm1(Dword step, Dword palette, Dword count, Dword position,
                         Dword tile, Dword destination);
#pragma aux mvlineasm1 parm [eax] [ebx] [ecx] [edx] [esi] [edi] value [eax] modify exact [eax ebx ecx edx esi edi];
extern void mvlineasm4(Dword count, Dword destination);
#pragma aux mvlineasm4 parm [ecx] [edi] modify exact [eax ebx ecx edx esi edi];

void rotated_sprite_masked_lane_0_above_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword base = esi(frame.column_destination);
    Dword pos = edx(raster_position[0]);
    Dword step = ecx(raster_increment[0]);
    Dword dest = edi(*(const volatile Dword *)((const volatile char *)ylookup + from_eax()));
    Dword palette = eax(raster_group_palettes[0]);
    Dword count, tile;
    frame.scratch_step = step;
    dest = edi(dest + base);
    tile = esi(raster_texture_offset[0]);
    count = ecx(from_ebx());
    palette = ebx(palette);
    step = eax(frame.scratch_step);
    raster_position[0] = mvlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_masked_lane_0_below_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword last = from_eax();
    Dword bottom = ebx(frame.common_bottom);
    Dword dest = edi(frame.tail_destination);
    Dword tile = esi(raster_texture_offset[0]);
    Dword pos = edx(raster_position[0]);
    Dword count = ecx(last);
    Dword step = eax(raster_increment[0]);
    Dword palette;
    count = ecx(count - bottom);
    palette = ebx(raster_group_palettes[0]);
    count = ecx(count - 1);
    mvlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_masked_lane_1_above_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword base = eax(frame.column_destination);
    Dword count = ecx(frame.common_top);
    Dword row = ebx(frame.lane_top[1]);
    Dword tile = esi(raster_texture_offset[1]);
    Dword dest = edi(ylookup[from_edi()]);
    Dword pos = edx(raster_position[1]);
    Dword palette, step;
    dest = edi(dest + base);
    count = ecx(count - row);
    palette = ebx(raster_group_palettes[1]);
    step = eax(raster_increment[1]);
    dest = edi(dest + 1);
    count = ecx(count - 1);
    raster_position[1] = mvlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_masked_lane_1_below_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword last = from_eax();
    Dword dest = edi(frame.tail_destination);
    Dword tile = esi(raster_texture_offset[1]);
    Dword pos = edx(raster_position[1]);
    Dword palette = ebx(raster_group_palettes[1]);
    Dword count = ecx(last);
    Dword bottom = eax(frame.common_bottom);
    Dword step;
    dest = edi(dest + 1);
    count = ecx(count - bottom);
    step = eax(raster_increment[1]);
    count = ecx(count - 1);
    mvlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_masked_lane_2_above_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword base = esi(frame.column_destination);
    Dword pos = edx(raster_position[2]);
    Dword palette = ebx(raster_group_palettes[2]);
    Dword row = eax(from_ecx());
    Dword dest = edi(ylookup[from_ecx()]);
    Dword count = ecx(frame.common_top);
    Dword tile, step;
    dest = edi(dest + base);
    tile = esi(raster_texture_offset[2]);
    dest = edi(dest + 2);
    count = ecx(count - row);
    step = eax(raster_increment[2]);
    count = ecx(count - 1);
    raster_position[2] = mvlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_masked_lane_2_below_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword last = from_eax();
    Dword dest = edi(frame.tail_destination);
    Dword bottom = ebx(frame.common_bottom);
    Dword tile = esi(raster_texture_offset[2]);
    Dword pos = edx(raster_position[2]);
    Dword count = ecx(last);
    Dword step = eax(raster_increment[2]);
    Dword palette;
    dest = edi(dest + 2);
    count = ecx(count - bottom);
    palette = ebx(raster_group_palettes[2]);
    count = ecx(count - 1);
    mvlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_masked_lane_3_above_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword base = ebx(frame.column_destination);
    Dword count = ecx(frame.common_top);
    Dword tile = esi(raster_texture_offset[3]);
    Dword row = eax(from_edx());
    Dword dest = edi(ylookup[from_edx()]);
    Dword pos = edx(raster_position[3]);
    Dword step, palette;
    dest = edi(dest + base);
    count = ecx(count - row);
    palette = ebx(raster_group_palettes[3]);
    step = eax(raster_increment[3]);
    dest = edi(dest + 3);
    count = ecx(count - 1);
    raster_position[3] = mvlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_masked_lane_3_below_common(void)
{
    volatile RotatedSpriteFrame frame;
    Dword last = from_eax();
    Dword dest = edi(frame.tail_destination);
    Dword tile = esi(raster_texture_offset[3]);
    Dword pos = edx(raster_position[3]);
    Dword palette = ebx(raster_group_palettes[3]);
    Dword count = ecx(last);
    Dword bottom = eax(frame.common_bottom);
    Dword step;
    dest = edi(dest + 3);
    count = ecx(count - bottom);
    step = eax(raster_increment[3]);
    count = ecx(count - 1);
    mvlineasm1(step, palette, count, pos, tile, dest);
}

void rotated_sprite_masked_common_span(void)
{
    volatile RotatedSpriteFrame frame;
    Dword base = ebx(frame.column_destination);
    Dword count = ecx(from_eax());
    Dword dest = edi(ylookup[from_edx()]);
    count = ecx(count - from_edx());
    dest = edi(dest + base);
    count = ecx(count + 1);
    mvlineasm4(count, dest);
}
