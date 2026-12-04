/* Align automap floor textures to the first wall and normalize the slope. */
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

extern const volatile Dword presentation_width, presentation_height;
extern volatile Dword globalx1, globalx2, globaly1, globaly2, globalposx, globalposy;

void automap_aligned_wall_start(void)
{
    volatile AutomapFrame frame;
    Dword offset = eax(frame.first_wall);
    const volatile char *first;
    offset = eax(offset << 5);
    first = wall + offset;
    edx(*(const volatile short *)(first + 8));
    edx(from_edx() << 5);
    esi(*(const volatile Dword *)first);
}

#pragma aux automap_aligned_wall_x_end value [ebp];
Dword automap_aligned_wall_x_end(void)
{
    return *(const volatile Dword *)(wall + from_edx());
}

#pragma aux automap_aligned_wall_delta_x value [ebp];
Dword automap_aligned_wall_delta_x(void)
{
    return from_ebp() - from_esi();
}

void automap_aligned_wall_length_squared(void)
{
    volatile AutomapFrame frame;
    edi(*(const volatile Dword *)(wall + from_eax() + 4));
    eax(from_ebp());
    eax(from_eax() * from_ebp());
    edx(*(const volatile Dword *)(wall + from_edx() + 4));
    edx(from_edx() - from_edi());
    frame.delta_y = from_edx();
    edx(from_edx() * from_edx());
    eax(from_eax() + from_edx());
}

void automap_prepare_wall_reciprocal(void)
{
    eax(0x100000);
    edx(from_eax());
    edx((long)from_edx() >> 31);
}

#pragma aux automap_wall_reciprocal value [eax];
long automap_wall_reciprocal(void)
{
    return (long)from_eax() / (long)from_ebx();
}

void automap_wall_projection_axes(void)
{
    volatile AutomapFrame frame;
    edi(frame.inverse_sine);
    esi(frame.delta_y);
    ebx(frame.inverse_cosine);
    frame.clip_flags = from_eax();
    eax(from_ebp());
}

void automap_project_wall_reference_x(void)
{
    volatile AutomapFrame frame;
    edx(frame.reference_x);
}

#pragma aux automap_reference_view_width value [ebp];
Dword automap_reference_view_width(void)
{
    return presentation_width;
}

void automap_shift_wall_reference_x(void)
{
    edx((long)from_edx() >> 8);
}

#pragma aux automap_wall_center_x value [ebp];
Dword automap_wall_center_x(void)
{
    return from_ebp() << 7;
}

void automap_prepare_wall_reference_y(void)
{
    volatile AutomapFrame frame;
    edx(from_edx() - from_ebp());
    ebx(frame.reference_y);
}

#pragma aux automap_save_wall_reference_x value [ebp];
Dword automap_save_wall_reference_x(void)
{
    return from_edx();
}

void automap_project_wall_reference_y(void)
{
    volatile AutomapFrame frame;
    Dword height = edx(presentation_height);
    ebx((long)from_ebx() >> 8);
    height = edx(height << 7);
    globaly1 = from_eax();
    ebx(from_ebx() - height);
    edi(from_eax());
    frame.delta_y = from_ebx();
}

#pragma aux automap_negate_wall_x_axis value [ebp];
Dword automap_negate_wall_x_axis(void)
{
    return 0u - from_ebp();
}

void automap_project_wall_origin_x(void)
{
    volatile AutomapFrame frame;
    edx(frame.delta_y);
    esi(from_ebp());
    edx(0u - from_edx());
    ebx(globalx1);
    eax(from_edx());
}

void automap_project_wall_origin_y(void)
{
    volatile AutomapFrame frame;
    esi(frame.delta_y);
    edi(globaly1);
    ebx(globalx1);
    globalposx = from_eax();
    eax(from_ebp());
}

void automap_set_aligned_wall_perpendicular_axes(void)
{
    volatile AutomapFrame frame;
    Dword index;
    globalposy = from_eax();
    globalx2 = eax(globalx1);
    ecx(from_eax());
    eax(globaly1);
    index = edx(frame.sector_index);
    globaly2 = from_eax();
    esi(from_eax());
    eax(index);
    eax(from_eax() << 2);
    eax(from_eax() + from_edx());
    eax(*(const volatile short *)(sector + from_eax() * 8 + 0x1a));
}

void automap_slope_adjustment_inputs(void)
{
    eax(from_eax() * from_eax());
    ecx(0u - from_ecx());
    globalx2 = from_ecx();
    esi(0u - from_esi());
    eax(from_eax() + 0x1000000);
    globaly2 = from_esi();
}

void automap_slope_scale_origin(void)
{
    eax(globalposy);
    ecx(from_ebx());
}

void automap_slope_scale_x_axis(void)
{
    globalposy = from_eax();
    eax(globalx2);
}

void automap_slope_scale_y_axis(void)
{
    globalx2 = from_eax();
    eax(globaly2);
}
