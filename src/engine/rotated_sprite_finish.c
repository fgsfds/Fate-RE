/* Reject offscreen quads and flush the remaining rotated sprite spans. */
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
    Dword bottom_edge, before_top_edge, top_edge, reverse_scan;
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
extern unsigned char cl(unsigned char);
#pragma aux cl = "" parm [cl] value [cl] modify exact [];

extern const volatile Dword ylookup[], draw_page_address;
extern const volatile Dword rx1[], ry1[];
extern void faketimerhandler(void);
#pragma aux faketimerhandler modify exact [eax ebx ecx edx];

void rotated_sprite_service_timer(void)
{
    faketimerhandler();
}

int rotated_sprite_has_columns_after_group(void)
{
    volatile RotatedSpriteFrame frame;
    Dword end = ecx(frame.end_column);
    return (long)from_ebp() < (long)end;
}

int rotated_sprite_has_pending_rows(void)
{
    volatile RotatedSpriteFrame frame;
    Dword stop = eax(frame.previous_top);
    Dword row = esi(frame.current_y);
    stop = eax(stop - 1);
    return (long)stop > (long)row;
}

int rotated_sprite_advance_pending_row(void)
{
    volatile RotatedSpriteFrame frame;
    Dword row = edi(from_esi() + 1);
    frame.current_y = row;
    return (frame.current_y & 31) == 0;
}

Dword rotated_sprite_pending_row_index(void)
{
    volatile RotatedSpriteFrame frame;
    return frame.current_y;
}

void rotated_sprite_pending_row_step(void)
{
    volatile RotatedSpriteFrame frame;
    Dword u_step = edx(frame.inverse_sine);
    Dword v_step, u;
    v_step = eax(from_eax() - from_ebp());
    u_step = edx(u_step * v_step);
    eax(v_step * frame.inverse_cosine);
    u = ebx(frame.texture_u);
    ebx(u + u_step);
}

void rotated_sprite_pending_row_source_column(void)
{
    volatile RotatedSpriteFrame frame;
    Dword u = from_ebx();
    frame.texture_u = u;
    u = ebx((long)u >> 16);
    ebx(u * from_ebp());
}

int rotated_sprite_pending_span_arguments(void)
{
    volatile RotatedSpriteFrame frame;
    Dword u = edx(frame.texture_u);
    Dword v = esi(frame.texture_v);
    Dword y, row, tex;
    edx(u << 16);
    v = esi(v + from_eax());
    ecx(0);
    y = eax(frame.current_y);
    frame.texture_v = v;
    row = edi(v);
    frame.pending_column = y;
    row = edi((long)row >> 16);
    esi(v << 16);
    al((unsigned char)frame.flags.value);
    ebx(from_ebx() + row);
    al(from_al() & 64);
    tex = edi(frame.tile_pixels);
    cl(from_al());
    y = eax(frame.current_y);
    ebx(from_ebx() + tex);
    eax(y << 2);
    return from_ecx() != 0;
}

void rotated_sprite_pending_span_destination(void)
{
    Dword row = from_eax();
    Dword line = edi(*(const volatile Dword *)((const volatile char *)ylookup + row));
    Dword page = ecx(draw_page_address);
    line = edi(line + from_ebp());
    edi(line + page);
    ecx(from_ebp());
}

extern void draw_sprite_horizontal_unrolled(Dword length, Dword tile, Dword flags,
                                           Dword u, Dword v, Dword destination);
#pragma aux draw_sprite_horizontal_unrolled parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
extern void draw_sprite_horizontal_masked(Dword length, Dword tile, Dword flags,
                                         Dword u, Dword v, Dword destination);
#pragma aux draw_sprite_horizontal_masked parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
extern void draw_sprite_horizontal_reverse(Dword length, Dword tile, Dword flags,
                                          Dword u, Dword v, Dword destination);
#pragma aux draw_sprite_horizontal_reverse parm [eax] [ebx] [ecx] [edx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

void rotated_sprite_flush_solid_row(void)
{
    Dword length = eax(from_ecx());
    length = eax(length - from_ebp());
    draw_sprite_horizontal_unrolled(length, from_ebx(), ecx(0), from_edx(), from_esi(), from_edi());
}

void rotated_sprite_flush_masked_row(void)
{
    Dword length = eax(from_ecx());
    length = eax(length - from_ebp());
    draw_sprite_horizontal_masked(length, from_ebx(), ecx(0), from_edx(), from_esi(), from_edi());
}

void rotated_sprite_reverse_flush_destination(void)
{
    volatile RotatedSpriteFrame frame;
    Dword right = edx(frame.end_column);
    Dword page = ecx(draw_page_address);
    edi(*(const volatile Dword *)((const volatile char *)ylookup + from_eax()));
}

void rotated_sprite_flush_reverse_row(void)
{
    Dword right = from_edx();
    Dword dest = edi(from_edi() + right);
    Dword length = eax(right);
    dest = edi(dest + from_ecx());
    length = eax(length - from_ebp());
    edx(0);
    ecx(0);
    draw_sprite_horizontal_reverse(length, from_ebx(), from_ecx(), from_edx(), from_esi(), dest);
}

int rotated_sprite_y0_precedes_clip_top(void)
{
    return (long)from_eax() < (long)from_ebp();
}

int rotated_sprite_y1_precedes_clip_top(void)
{
    return (long)from_ebp() > (long)ry1[1];
}

int rotated_sprite_y2_precedes_clip_top(void)
{
    return (long)from_edx() < (long)from_ebp();
}

int rotated_sprite_y3_precedes_clip_top(void)
{
    return (long)from_ebp() > (long)ry1[3];
}

int rotated_sprite_y_after_clip_bottom_0(void) { return (long)from_ebp() < (long)ry1[0]; }
int rotated_sprite_y_after_clip_bottom_1(void) { return (long)from_ebp() < (long)ry1[1]; }
int rotated_sprite_y_after_clip_bottom_2(void) { return (long)from_ebp() < (long)ry1[2]; }
int rotated_sprite_y_after_clip_bottom_3(void) { return (long)from_ebp() < (long)ry1[3]; }

int rotated_sprite_x1_precedes_clip_left(void)
{
    return (long)from_edi() > (long)rx1[1];
}

int rotated_sprite_x3_precedes_clip_left(void)
{
    return (long)from_edi() > (long)rx1[3];
}

int rotated_sprite_x_after_clip_right_0(void) { return (long)from_ecx() < (long)rx1[0]; }
int rotated_sprite_x_after_clip_right_1(void) { return (long)from_ecx() < (long)rx1[1]; }
int rotated_sprite_x_after_clip_right_2(void) { return (long)from_ecx() < (long)rx1[2]; }
int rotated_sprite_x_after_clip_right_3(void) { return (long)from_ecx() < (long)rx1[3]; }

extern void setup_sprite_horizontal_reverse(Dword u, Dword palette, Dword x_step, Dword integer_step,
                                            Dword v, Dword extra);
#pragma aux setup_sprite_horizontal_reverse parm [eax] [edx] [ebx] [ecx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
extern void setup_sprite_horizontal_unrolled(Dword u, Dword palette, Dword x_step, Dword integer_step,
                                             Dword v, Dword extra);
#pragma aux setup_sprite_horizontal_unrolled parm [eax] [edx] [ebx] [ecx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];
extern void setup_sprite_horizontal_masked(Dword u, Dword palette, Dword x_step, Dword integer_step,
                                           Dword v, Dword extra);
#pragma aux setup_sprite_horizontal_masked parm [eax] [edx] [ebx] [ecx] [esi] [edi] modify exact [eax ebx ecx edx esi edi];

void rotated_sprite_horizontal_whole_step(void)
{
    volatile RotatedSpriteFrame frame;
    Dword step, height;
    al((unsigned char)frame.flags.value);
    al(from_al() & 64);
    step = ecx(frame.texture_x_step);
    height = esi(frame.tile_height);
    step = ecx((long)step >> 16);
    ecx(step * height);
    edx(frame.texture_y_step);
    ebx(frame.texture_y_step);
}

int rotated_sprite_horizontal_solid_step(void)
{
    eax((unsigned char)from_al());
    edx((long)from_edx() >> 16);
    ebx(from_ebx() << 16);
    ecx(from_ecx() + from_edx());
    return from_eax() != 0;
}

void rotated_sprite_setup_horizontal_reverse(void)
{
    volatile RotatedSpriteFrame frame;
    Dword palette = edx(frame.shade_lookup);
    edi(0);
    esi(0);
    eax(0);
    setup_sprite_horizontal_reverse(from_eax(), palette, from_ebx(), from_ecx(), from_esi(), from_edi());
}

void rotated_sprite_setup_horizontal_unrolled(void)
{
    volatile RotatedSpriteFrame frame;
    Dword palette = edx(frame.shade_lookup);
    edi(0);
    eax(from_ebp());
    frame.reverse_scan = from_edi();
    setup_sprite_horizontal_unrolled(from_eax(), palette, from_ebx(), from_ecx(), from_esi(), from_edi());
}

void rotated_sprite_setup_horizontal_masked(void)
{
    volatile RotatedSpriteFrame frame;
    Dword palette = edx(frame.shade_lookup);
    eax(from_ebp());
    edi(0);
    setup_sprite_horizontal_masked(from_eax(), palette, from_ebx(), from_ecx(), from_esi(), from_edi());
}

int rotated_sprite_x0_precedes_clip_left(void)
{
    return (long)from_eax() < (long)from_edi();
}

int rotated_sprite_x2_precedes_clip_left(void)
{
    return (long)from_edx() < (long)from_edi();
}

int rotated_sprite_has_another_column(void)
{
    volatile RotatedSpriteFrame frame;
    return (long)from_ebp() < (long)frame.end_column;
}

int rotated_sprite_needs_reverse_scan(void)
{
    volatile RotatedSpriteFrame frame;
    return frame.reverse_scan != 0;
}
