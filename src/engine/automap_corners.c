/* Construct the four projected floor sprite corners for the automap. */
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

extern const volatile short tilesizy[];
extern volatile Dword polygon_successor[];

#pragma aux automap_read_width value [ebp];
Dword automap_read_width(void)
{
    volatile AutomapFrame frame;
    return frame.tile_width;
}

void automap_sprite_repeat_pointer(void)
{
    volatile AutomapFrame frame;
    edi(frame.sprite_record);
}

#pragma aux automap_halve_width value [ebp];
Dword automap_halve_width(void)
{
    return (long)from_ebp() >> 1;
}

void automap_read_x_repeat(void)
{
    const volatile AutomapSprite *sprite = (const volatile AutomapSprite *)from_edi();
    edi(sprite->x_repeat);
}

#pragma aux automap_offset_width value [ebp];
Dword automap_offset_width(void)
{
    return from_ebp() + from_ebx();
}

#pragma aux automap_scale_width value [ebp];
Dword automap_scale_width(void)
{
    return from_ebp() * from_edi();
}

void automap_tile_height_and_y_repeat(void)
{
    volatile AutomapFrame frame;
    const volatile AutomapSprite *sprite = (const volatile AutomapSprite *)ecx(frame.sprite_record);
    Dword height = esi(tilesizy[from_eax()]);
    eax(0);
    al(sprite->y_repeat);
    frame.y_repeat = from_eax();
    eax(height);
    eax((long)from_eax() >> 1);
    eax(from_eax() + from_edx());
    edx(frame.y_repeat);
    edx(from_edx() * from_eax());
    ecx(16);
    ebx(from_ebp());
    eax(frame.sprite_sine);
    frame.delta_y = from_edx();
}

void automap_sprite_first_x_term(void)
{
    volatile AutomapFrame frame;
    const volatile AutomapSprite *sprite = (const volatile AutomapSprite *)edx(frame.sprite_record);
    Dword x = edx(sprite->x);
    ebx(frame.delta_y);
    x = edx(x + from_eax());
    eax(frame.sprite_cosine);
    frame.intermediate = x;
}

void automap_sprite_first_x(void)
{
    volatile AutomapFrame frame;
    Dword x = edx(frame.intermediate);
    x = edx(x + from_eax());
    eax(frame.sprite_sine);
    frame.x0 = x;
}

void automap_sprite_first_y_term(void)
{
    volatile AutomapFrame frame;
    const volatile AutomapSprite *sprite = (const volatile AutomapSprite *)edx(frame.sprite_record);
    Dword y = edx(sprite->y);
    ebx(from_ebp());
    y = edx(y + from_eax());
    eax(frame.sprite_cosine);
    frame.intermediate = y;
}

void automap_sprite_first_y(void)
{
    volatile AutomapFrame frame;
    Dword y;
    ecx(frame.tile_width);
    ebx(from_edi());
    ebx(from_ebx() * from_ecx());
    edi(frame.y_repeat);
    edi(from_edi() * from_esi());
    y = edx(frame.intermediate);
    y = edx(y - from_eax());
    eax(frame.sprite_sine);
    ecx(16);
    frame.y0 = y;
}

void automap_sprite_second_x(void)
{
    volatile AutomapFrame frame;
    Dword x = edx(frame.x0);
    x = edx(x - from_eax());
    eax(frame.sprite_cosine);
    frame.x1 = x;
}

void automap_sprite_second_y(void)
{
    volatile AutomapFrame frame;
    Dword y = edx(frame.y0);
    ebx(from_edi());
    y = edx(y + from_eax());
    eax(frame.sprite_cosine);
    frame.y1 = y;
}

void automap_sprite_trailing_x(void)
{
    volatile AutomapFrame frame;
    Dword offset = esi(from_eax());
    Dword x;
    offset = esi(0u - offset);
    x = eax(frame.x1);
    frame.x2 = eax(x + offset);
    x = eax(frame.x0);
    x = eax(x + offset);
    edi(2);
    frame.x3 = x;
    eax(frame.sprite_sine);
}

#pragma aux automap_sprite_third_successor value [ebp];
Dword automap_sprite_third_successor(void)
{
    return 3;
}

void automap_sprite_third_y(void)
{
    volatile AutomapFrame frame;
    Dword offset, y;
    edx(4);
    ecx(frame.origin_x);
    ebx(frame.scaled_sine);
    offset = esi(from_eax());
    y = eax(frame.y1);
    offset = esi(0u - offset);
    polygon_successor[1] = from_edi();
    y = eax(y + offset);
    polygon_successor[2] = from_ebp();
    frame.y2 = y;
    eax(frame.y0);
}

#pragma aux automap_sprite_first_world_x value [ebp];
Dword automap_sprite_first_world_x(void)
{
    volatile AutomapFrame frame;
    return frame.x0;
}

void automap_sprite_fourth_y(void)
{
    volatile AutomapFrame frame;
    Dword y = eax(from_eax() + from_esi());
    esi(1);
    frame.y3 = y;
    polygon_successor[0] = from_esi();
    eax(0);
    esi(frame.origin_y);
    polygon_successor[3] = from_eax();
    frame.clip_flags = from_eax();
    eax(frame.y0);
    edi(frame.scaled_cosine);
    eax(from_eax() - from_esi());
}

#pragma aux automap_sprite_first_x_delta value [ebp];
Dword automap_sprite_first_x_delta(void)
{
    return from_ebp() - from_ecx();
}

void automap_first_corner_projection_inputs(void)
{
    volatile AutomapFrame frame;
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0u - from_esi());
    eax(from_ebp());
    frame.vertex_count = from_edx();
}
