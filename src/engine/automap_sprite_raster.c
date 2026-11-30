/* Form automap floor sprite texture axes and submit raster spans. */
typedef unsigned long Dword;
typedef struct {
    Dword origin_y, origin_x, y_repeat, sprite_cosine;
    Dword tile_width, x0, sort_gap, intermediate;
    Dword x3, y3, y2, x2, x1, y1, sprite_sine, reference_y, y0, reference_x;
    Dword inverse_sine, inverse_cosine, first_wall, scaled_cosine, scaled_sine;
    Dword aspect_sine, aspect_cosine, bottom, left, top, right;
    const volatile char *sector_record;
    Dword sector_index, sprite_record, wall_count, vertex_count, sprite_count;
    const volatile char *wall_record;
    Dword corner_x, delta_y, clip_flags;
} AutomapFrame;

extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void), from_esi(void), from_edi(void), from_ebp(void);
extern short ax(short), from_ax(void), from_dx(void);
extern unsigned char al(unsigned char), dl(unsigned char), from_al(void);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];

extern const volatile Dword window_left, window_top, window_right, window_bottom, viewingrange;
extern const volatile short numsectors, sintable[];
extern volatile Dword permanent_sprite_phase;
extern volatile unsigned char automap_drawn_sectors[];
extern const volatile unsigned char show_2d_sectors[], pow2char[];
extern const volatile char sector[], wall[];

typedef struct {
    Dword x, y, z;
    short status, tile;
    unsigned char before_scale[4];
    unsigned char x_repeat, y_repeat;
    signed char x_offset, y_offset;
    short sector, list;
    short angle, owner;
    unsigned char motion[12];
} AutomapSprite;

extern volatile Dword globalx1, globalx2, globaly1, globaly2, globalposx, globalposy, asm1, asm2;
extern unsigned char ah(unsigned char);
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
extern void msethlineshift(Dword, Dword), tsethlineshift(Dword, Dword), fillpolygon(Dword);
#pragma aux msethlineshift parm [eax] [ebx] modify exact [eax ebx ecx edx esi edi];
#pragma aux tsethlineshift parm [eax] [ebx] modify exact [eax ebx ecx edx esi edi];
#pragma aux fillpolygon parm [eax] modify exact [eax];

int automap_sprite_uses_translucent_spans(void)
{
    volatile AutomapFrame frame;
    const volatile AutomapSprite *sprite;
    globalposy = from_eax();
    sprite = (const volatile AutomapSprite *)eax(frame.sprite_record);
    ax(sprite->status);
    ah(0);
    al(from_al() & 2);
    eax(from_ax());
    return from_eax() != 0;
}

void automap_setup_masked_sprite_spans(void)
{
    volatile AutomapFrame frame;
    Dword height = ebx(frame.delta_y);
    Dword width = eax(from_ebp());
    msethlineshift(width, height);
}

void automap_setup_translucent_sprite_spans(void)
{
    volatile AutomapFrame frame;
    Dword height = ebx(frame.delta_y);
    Dword width = eax(from_ebp());
    tsethlineshift(width, height);
}

#pragma aux automap_read_sprite_x_axis value [ebp];
Dword automap_read_sprite_x_axis(void)
{
    return globalx1;
}

void automap_read_sprite_x_mirror_state(void)
{
    eax(globaly1);
    edx(globalposx);
}

#pragma aux automap_flip_sprite_x_axis value [ebp];
Dword automap_flip_sprite_x_axis(void)
{
    return 0u - from_ebp();
}

void automap_set_mirrored_sprite_x(void)
{
    eax(0u - from_eax());
    edx(0u - from_edx());
    globalx1 = from_ebp();
    globaly1 = from_eax();
    globalposx = from_edx();
}

void automap_scale_and_fill_sprite_polygon(void)
{
    volatile AutomapFrame frame;
    Dword step_x = eax(globaly1);
    Dword x_axis = ebx(globalx1);
    Dword x_origin = ecx(globalposx);
    Dword y_axis = esi(globaly2);
    Dword y_origin = edi(globalposy);
    step_x = eax(step_x << 2);
    x_axis = ebx(x_axis << 2);
    x_origin = ecx(x_origin << 22);
    y_axis = esi(y_axis << 2);
    y_origin = edi(y_origin << 22);
    asm1 = step_x;
    globalx1 = x_axis;
    eax(globalx2);
    globalposx = x_origin;
    eax(from_eax() << 2);
    globaly2 = y_axis;
    asm2 = from_eax();
    eax(frame.vertex_count);
    globalposy = y_origin;
    fillpolygon(from_eax());
}

void automap_advance_sprite_draw(void)
{
    volatile AutomapFrame frame;
    --frame.sector_index;
}

int automap_has_sprite_to_draw(void)
{
    volatile AutomapFrame frame;
    return (long)edx(frame.sector_index) >= 0;
}

extern volatile unsigned char automap_texture_flags;
extern const volatile Dword presentation_width, presentation_height;

void automap_sprite_blend_bit(void)
{
    volatile AutomapFrame frame;
    const volatile AutomapSprite *sprite = (const volatile AutomapSprite *)eax(frame.sprite_record);
    ax(sprite->status);
    ah(0);
    al(from_al() & 2);
    eax(from_ax());
}

#pragma aux automap_read_sprite_second_x value [ebp];
Dword automap_read_sprite_second_x(void)
{
    volatile AutomapFrame frame;
    return frame.x1;
}

void automap_sprite_blend_and_u_axis_inputs(void)
{
    volatile AutomapFrame frame;
    Dword blend = eax((long)from_eax() >> 1);
    edi(frame.x0);
    eax(blend + 1);
    edx(frame.y0);
    automap_texture_flags = from_al();
    eax(frame.y1);
}

#pragma aux automap_sprite_u_x_delta value [ebp];
Dword automap_sprite_u_x_delta(void)
{
    return from_ebp() - from_edi();
}

int automap_sprite_u_axis_is_degenerate(void)
{
    volatile AutomapFrame frame;
    Dword y = eax(from_eax() - from_edx());
    Dword x = edx(from_ebp());
    x = edx(x * from_ebp());
    frame.delta_y = y;
    eax(y * y);
    x = edx(x + from_eax());
    frame.clip_flags = x;
    return x == 0;
}

void automap_sprite_inverse_axis_inputs(void)
{
    volatile AutomapFrame frame;
    eax(0x40000000u);
    edx(from_eax());
    esi(frame.clip_flags);
    edx((long)from_edx() >> 31);
}

void automap_sprite_first_axis_scale(void)
{
    volatile AutomapFrame frame;
    edi(frame.inverse_sine);
    esi(frame.delta_y);
    ebx(frame.inverse_cosine);
    frame.clip_flags = from_eax();
    eax(from_ebp());
}

void automap_sprite_second_axis_scale(void)
{
    volatile AutomapFrame frame;
    edi(frame.inverse_sine);
    ebx(frame.inverse_cosine);
    esi(frame.delta_y);
    frame.clip_flags = from_eax();
    eax(from_ebp());
}

void automap_sprite_rescale_axis_inputs(void)
{
    volatile AutomapFrame frame;
    ebx(frame.clip_flags);
    esi(frame.delta_y);
    edi(frame.inverse_cosine);
}

void automap_save_sprite_x_axis(void)
{
    volatile AutomapFrame frame;
    ebx(frame.inverse_sine);
    globalx1 = from_eax();
    esi(0u - from_esi());
    eax(from_ebp());
}

void automap_save_sprite_y_axis(void)
{
    volatile AutomapFrame frame;
    ebx(frame.inverse_sine);
    globalx2 = from_eax();
    esi(0u - from_esi());
    eax(from_ebp());
}

void automap_get_sprite_axis_scale(void)
{
    volatile AutomapFrame frame;
    ebx(frame.clip_flags);
}

#pragma aux automap_read_sprite_first_y value [ebp];
Dword automap_read_sprite_first_y(void)
{
    volatile AutomapFrame frame;
    return frame.y0;
}

void automap_sprite_v_axis_inputs(void)
{
    volatile AutomapFrame frame;
    Dword base_x = edx(frame.x0);
    globaly1 = from_eax();
    eax(frame.x3);
    edi(frame.y3);
    eax(from_eax() - base_x);
}

#pragma aux automap_sprite_v_y_delta value [ebp];
Dword automap_sprite_v_y_delta(void)
{
    return from_ebp() - from_edi();
}

int automap_sprite_v_axis_is_degenerate(void)
{
    volatile AutomapFrame frame;
    Dword x;
    frame.delta_y = from_eax();
    x = eax(from_ebp());
    x = eax(x * from_ebp());
    edx(frame.delta_y);
    edx(from_edx() * from_edx());
    x = eax(x + from_edx());
    frame.clip_flags = x;
    return x == 0;
}

void automap_center_sprite_texture_reference(void)
{
    volatile AutomapFrame frame;
    Dword x = eax(frame.reference_x);
    Dword center_x = edx(presentation_width);
    Dword y, center_y;
    x = eax((long)x >> 8);
    center_x = edx(center_x << 7);
    x = eax(x - center_x);
    y = edx(frame.reference_y);
    frame.reference_x = x;
    center_y = eax(presentation_height);
    y = edx((long)y >> 8);
    center_y = eax(center_y << 7);
    edi(globaly1);
    y = edx(y - center_y);
    ebx(globalx1);
    ecx(y);
    esi(frame.reference_x);
    ecx(0u - from_ecx());
    esi(0u - from_esi());
    eax(from_ecx());
    frame.reference_y = y;
}

void automap_publish_sprite_x_origin(void)
{
    volatile AutomapFrame frame;
    edi(globaly2);
    ebx(globalx2);
    globalposx = from_eax();
    esi(from_ecx());
    eax(frame.reference_x);
}
