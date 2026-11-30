/* Project automap wall vertices and assemble polygon input. */
typedef unsigned long Dword;
typedef struct {
    Dword origin_y, origin_x;
    unsigned char before_reference_y[0x34];
    Dword reference_y, unused_40, reference_x;
    Dword inverse_sine, inverse_cosine, first_wall, scaled_cosine, scaled_sine;
    Dword aspect_sine, aspect_cosine, bottom, left, top, right;
    const volatile char *sector_record;
    Dword sprite_count, previous_index, wall_count, vertex_count, sector_index;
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

extern const volatile Dword presentation_width, presentation_height, automap_xyaspect;
extern volatile Dword rx1[], ry1[], polygon_successor[];

#pragma aux automap_projection_wall_record value [ebp];
Dword automap_projection_wall_record(void)
{
    volatile AutomapFrame frame;
    return (Dword)frame.wall_record;
}

void automap_projection_origin(void)
{
    volatile AutomapFrame frame;
    edx(frame.origin_x);
    eax((Dword)frame.wall_record);
    ebx(frame.origin_y);
    edi(frame.scaled_cosine);
}

#pragma aux automap_projection_vertex_x value [ebp];
Dword automap_projection_vertex_x(void)
{
    return *(const volatile Dword *)from_ebp();
}

void automap_projection_vertex_y(void)
{
    const volatile Dword *vertex = (const volatile Dword *)from_eax();
    eax(vertex[1]);
}

#pragma aux automap_projection_delta_x value [ebp];
Dword automap_projection_delta_x(void)
{
    return from_ebp() - from_edx();
}

void automap_wall_projection_inputs(void)
{
    volatile AutomapFrame frame;
    Dword y = eax(from_eax() - from_ebx());
    ebx(frame.scaled_sine);
    esi(y);
    frame.delta_y = y;
    esi(0 - from_esi());
    eax(from_ebp());
}

void automap_offset_projected_x(void)
{
    volatile AutomapFrame frame;
    Dword center = edx(presentation_width);
    edi(frame.aspect_cosine);
    center = edx(center << 15);
    ebx(frame.aspect_sine);
    eax(from_eax() + center);
    esi(from_ebp());
    frame.corner_x = from_eax();
    eax(frame.delta_y);
}

#pragma aux automap_reload_corner_x value [ebp];
Dword automap_reload_corner_x(void)
{
    volatile AutomapFrame frame;
    return frame.corner_x;
}

void automap_clip_edge_differences(void)
{
    volatile AutomapFrame frame;
    Dword bottom = edx(frame.bottom);
    Dword center = esi(presentation_height);
    Dword top = edi(frame.top);
    Dword right = ebx(frame.right);
    Dword x = from_ebp();
    center = esi(center << 15);
    esi(center + from_eax());
    ebx(right - x);
    ecx(from_esi());
    eax(x);
    ecx(from_ecx() - top);
    edi(frame.left);
    edx(bottom - from_esi());
    eax(from_eax() - from_edi());
}

#pragma aux automap_read_clip_flags value [ebp];
Dword automap_read_clip_flags(void)
{
    volatile AutomapFrame frame;
    return frame.clip_flags;
}

void automap_wall_vertex_context(void)
{
    volatile AutomapFrame frame;
    edx(frame.corner_x);
    ebx(frame.first_wall);
    edi((Dword)frame.wall_record);
}

#pragma aux automap_accumulate_clip_flags value [ebp];
Dword automap_accumulate_clip_flags(void)
{
    return from_ebp() | from_eax();
}

void automap_record_wall_vertex(void)
{
    volatile AutomapFrame frame;
    Dword index = eax(frame.vertex_count);
    Dword remaining;
    const volatile short *record;
    Dword current;
    frame.clip_flags = from_ebp();
    current = edi(from_edi() + 32);
    ecx(index + 1);
    rx1[index] = from_edx();
    ry1[index] = from_esi();
    record = (const volatile short *)edx((Dword)frame.wall_record);
    remaining = esi(frame.wall_count);
    frame.vertex_count = from_ecx();
    remaining = esi(remaining - 1);
    edx(record[4]);
    frame.wall_record = (const volatile char *)current;
    edx(from_edx() - from_ebx());
    frame.wall_count = remaining;
    polygon_successor[index] = from_edx();
}

void automap_reference_corner(void)
{
    volatile AutomapFrame frame;
    Dword center, y;
    frame.reference_x = eax(rx1[0]);
    center = eax(presentation_height);
    y = edx(ry1[0]);
    center = eax(center << 15);
    y = edx(y - center);
    ebx(automap_xyaspect);
    eax(y);
}

void automap_reference_y(void)
{
    volatile AutomapFrame frame;
    Dword center = edx(presentation_height);
    center = edx(center << 15);
    frame.reference_y = eax(from_eax() + center);
}
