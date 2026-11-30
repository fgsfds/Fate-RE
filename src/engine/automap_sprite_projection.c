/* Project automap floor sprite vertices and pack viewport clipping masks. */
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

extern volatile Dword rx1[], ry1[];
extern const volatile Dword presentation_height;

void automap_clip_left_sign(void)
{
    eax((long)from_eax() >> 31);
}

void automap_shift_clip_right_into_carry(void)
{
    Dword difference = from_ebx();
    ebx(difference + difference);
}

void automap_shift_clip_top_into_carry(void)
{
    Dword difference = from_ecx();
    ecx(difference + difference);
}

void automap_shift_clip_bottom_into_carry(void)
{
    Dword difference = from_edx();
    edx(difference + difference);
}

void automap_pack_clip_flags(void)
{
    ebx(from_eax());
    ebx(from_ebx() << 4);
    al(from_al() | 0xf0);
    eax(from_eax() ^ from_ebx());
}

void automap_first_sprite_clip_flags(void)
{
    volatile AutomapFrame frame;
    edx(frame.origin_y);
    frame.clip_flags = from_eax();
    rx1[0] = from_ebp();
}

#pragma aux automap_read_second_sprite_x value [ebp];
Dword automap_read_second_sprite_x(void)
{
    volatile AutomapFrame frame;
    return frame.x1;
}

void automap_second_sprite_projection_setup(void)
{
    volatile AutomapFrame frame;
    eax(frame.origin_x);
    edi(frame.scaled_cosine);
}

#pragma aux automap_second_sprite_delta_x value [ebp];
Dword automap_second_sprite_delta_x(void)
{
    return from_ebp() - from_eax();
}

void automap_second_sprite_projected_y_inputs(void)
{
    volatile AutomapFrame frame;
    eax(frame.y1);
    ebx(frame.scaled_sine);
    eax(from_eax() - from_edx());
    ry1[0] = from_esi();
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0u - from_esi());
    eax(from_ebp());
}

void automap_second_sprite_top_and_bottom(void)
{
    volatile AutomapFrame frame;
    Dword center = esi(presentation_height);
    center = esi(center << 15);
    esi(center + from_eax());
    edx(frame.bottom);
    ebx(frame.top);
    edi(frame.corner_x);
}

#pragma aux automap_sprite_read_left_edge value [ebp];
Dword automap_sprite_read_left_edge(void)
{
    volatile AutomapFrame frame;
    return frame.left;
}

void automap_second_sprite_edge_differences(void)
{
    volatile AutomapFrame frame;
    ecx(from_esi());
    eax(from_edi());
    edx(from_edx() - from_esi());
    ecx(from_ecx() - from_ebx());
    ebx(frame.right);
    eax(from_eax() - from_ebp());
    ebx(from_ebx() - from_edi());
}

#pragma aux automap_read_third_sprite_x value [ebp];
Dword automap_read_third_sprite_x(void)
{
    volatile AutomapFrame frame;
    return frame.x2;
}

void automap_save_second_sprite_vertex(void)
{
    volatile AutomapFrame frame;
    edx(frame.clip_flags);
    ebx(frame.origin_x);
    ecx(frame.origin_y);
    rx1[1] = from_edi();
    ry1[1] = from_esi();
    edi(frame.scaled_cosine);
    edx(from_edx() | from_eax());
    eax(frame.y2);
}

#pragma aux automap_third_sprite_delta_x value [ebp];
Dword automap_third_sprite_delta_x(void)
{
    return from_ebp() - from_ebx();
}

void automap_third_sprite_projected_y_inputs(void)
{
    volatile AutomapFrame frame;
    eax(from_eax() - from_ecx());
    ebx(frame.scaled_sine);
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0u - from_esi());
    eax(from_ebp());
    frame.clip_flags = from_edx();
}

#pragma aux automap_projected_sprite_x value [ebp];
Dword automap_projected_sprite_x(void)
{
    volatile AutomapFrame frame;
    return frame.corner_x;
}

#pragma aux automap_read_sprite_clip_flags value [ebp];
Dword automap_read_sprite_clip_flags(void)
{
    volatile AutomapFrame frame;
    return frame.clip_flags;
}

#pragma aux automap_merge_sprite_clip_flags value [ebp];
Dword automap_merge_sprite_clip_flags(void)
{
    return from_ebp() | from_eax();
}

void automap_save_third_sprite_y(void)
{
    volatile AutomapFrame frame;
    edx(frame.corner_x);
    ebx(rx1[1]);
    ecx(ry1[0]);
    edi(ry1[1]);
    ry1[2] = from_esi();
}

void automap_derive_fourth_sprite_y(void)
{
    volatile AutomapFrame frame;
    eax(frame.corner_x);
    frame.clip_flags = from_ebp();
    esi(from_esi() + from_ecx());
}

#pragma aux automap_read_sprite_top_edge value [ebp];
Dword automap_read_sprite_top_edge(void)
{
    volatile AutomapFrame frame;
    return frame.top;
}

void automap_fourth_sprite_edge_differences(void)
{
    volatile AutomapFrame frame;
    rx1[2] = from_eax();
    esi(from_esi() - from_edi());
    edi(frame.left);
    eax(rx1[0]);
    ecx(from_esi());
    eax(from_eax() + from_edx());
    ecx(from_ecx() - from_ebp());
    edx(frame.bottom);
    eax(from_eax() - from_ebx());
    ebx(frame.right);
    frame.corner_x = from_eax();
    edx(from_edx() - from_esi());
    ebx(from_ebx() - from_eax());
    eax(from_eax() - from_edi());
}

int automap_fourth_sprite_vertex_outside(void)
{
    volatile AutomapFrame frame;
    rx1[3] = eax(frame.corner_x);
    eax(from_ebp());
    ry1[3] = from_esi();
    eax(from_eax() & 0xf0);
    frame.clip_flags = from_ebp();
    return from_eax() != 0xf0;
}
