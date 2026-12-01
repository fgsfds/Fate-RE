/* Project 2D-map walls and prepare wall line inputs. */
typedef unsigned long Dword;
typedef long Coord;
extern Dword eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern unsigned char al(unsigned char);
#pragma aux al = "" parm [al] value [al] modify exact [];
extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void);
extern Dword from_esi(void), from_edi(void), from_ebp(void);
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

typedef struct {
    Dword zoom, sine, center_y, center_x, auxiliary_x, auxiliary_y;
    Dword line_color, first_x, second_x, index, marker_x, marker_y, marker_x2, marker_y2;
    Dword before_color[5];
    unsigned char wall_color;
} MapLineFrame;

typedef struct {
    Dword pushed_color, zoom, sine, center_y, center_x, auxiliary_x, auxiliary_y;
    Dword line_color, first_x, second_x;
} MapLineWithColor;

extern volatile Dword wall_x[], wall_y[], ydim16;
extern const volatile short editstatus;
extern unsigned char from_al(void);
extern short ax(short), from_ax(void);
extern unsigned char ah(unsigned char);
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
extern void drawline16(Dword, Dword, Dword, Dword, Dword);
#pragma aux drawline16 parm [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

void map_wall_first_x_scale_inputs(void)
{
    volatile MapLineFrame frame;
    edi(frame.center_x);
    eax(*(const volatile Dword *)from_esi());
    ebx(frame.zoom);
    eax(from_eax() - from_edi());
}

#pragma aux map_wall_center_y value [ebp];
Dword map_wall_center_y(void)
{
    volatile MapLineFrame frame;
    return frame.center_y;
}

void map_wall_first_y_scale_inputs(void)
{
    volatile MapLineFrame frame;
    frame.first_x = from_eax();
    frame.marker_x = from_eax();
    eax(*(const volatile Dword *)(from_esi() + 4));
    eax(from_eax() - from_ebp());
}

void map_wall_second_x_scale_inputs(void)
{
    volatile MapLineFrame frame;
    edi(from_eax());
    frame.marker_y = from_eax();
    eax(*(const volatile short *)(from_esi() + 8));
    eax(from_eax() << 5);
    edx(frame.center_x);
    eax(*(const volatile Dword *)((const volatile unsigned char *)wall_x + from_eax()));
    eax(from_eax() - from_edx());
}

void map_wall_second_y_scale_inputs(void)
{
    volatile MapLineFrame frame;
    frame.second_x = from_eax();
    frame.marker_x2 = from_eax();
    eax(*(const volatile short *)(from_esi() + 8));
    eax(from_eax() << 5);
    eax(*(const volatile Dword *)((const volatile unsigned char *)wall_y + from_eax()));
    eax(from_eax() - from_ebp());
}

#pragma aux map_wall_store_scaled_second_y value [ebp];
Dword map_wall_store_scaled_second_y(void)
{
    return from_eax();
}

int map_wall_uses_thick_line(void)
{
    volatile MapLineFrame frame;
    frame.marker_y2 = from_eax();
    ax(*(const volatile short *)(from_esi() + 14));
    ah(0);
    al(from_al() & 0x40);
    eax(from_ax());
    return (Coord)from_eax() > 0;
}

int map_thick_wall_x_reversed(void)
{
    volatile MapLineFrame frame;
    eax(frame.second_x);
    ecx(frame.first_x);
    eax(from_eax() - from_ecx());
    return (Coord)from_eax() < 0;
}

int map_thick_wall_y_reversed(void)
{
    edx(from_eax());
    eax(from_ebp());
    eax(from_eax() - from_edi());
    return (Coord)from_eax() < 0;
}

void map_reverse_wall_delta(void)
{
    eax(0UL - from_eax());
}

int map_thick_wall_more_vertical(void)
{
    return (Coord)from_edx() < (Coord)from_eax();
}

void map_copy_wall_color(void)
{
    volatile MapLineFrame frame;
    eax(0);
    al(frame.wall_color);
    frame.line_color = from_eax();
}

void map_thick_horizontal_lower_line(void)
{
    volatile MapLineWithColor frame;
    eax(frame.second_x);
    eax(from_eax() + 320);
    ecx(from_ebp() + 201);
    frame.auxiliary_x = from_eax();
    eax(frame.first_x);
    edx(from_edi() + 201);
    eax(from_eax() + 320);
    ebx(frame.auxiliary_x);
    frame.auxiliary_y = from_eax();
}

void map_finish_thick_wall_color(void)
{
    volatile MapLineFrame frame;
    frame.wall_color += 8;
}

int map_wall_marker_zoom_sufficient(void)
{
    volatile MapLineFrame frame;
    return (Coord)frame.zoom >= 256;
}

int map_wall_marker_editor_enabled(void)
{
    eax(editstatus);
    return from_eax() == 1;
}

int map_wall_marker_x_inside(void)
{
    return (Coord)from_ebp() >= 2;
}

int map_wall_marker_x_within_width(void)
{
    return (Coord)from_ebp() <= 637;
}

int map_wall_marker_y_inside(void)
{
    return (Coord)from_edi() >= 2;
}

int map_wall_marker_y_within_height(void)
{
    edx(ydim16);
    edx(from_edx() - 3);
    return (Coord)from_edi() <= (Coord)from_edx();
}

void map_thick_horizontal_upper_line_xy(void)
{
    volatile MapLineFrame frame;
    ecx(frame.line_color);
    ebx(frame.auxiliary_x);
    eax(frame.auxiliary_y);
}

void map_thick_horizontal_upper_line_y(void)
{
    edx(from_edi() + 199);
    ecx(from_ebp() + 199);
}

void map_thick_vertical_begin_x(void)
{
    volatile MapLineFrame frame;
    ebx(frame.second_x);
}

#pragma aux map_thick_vertical_second_y value [ebp];
Dword map_thick_vertical_second_y(void)
{
    return from_ebp() + 200;
}

void map_thick_vertical_right_line_prefix(void)
{
    volatile MapLineFrame frame;
    eax(0);
    edi(from_edi() + 200);
    al(frame.wall_color);
    ebx(from_ebx() + 321);
    frame.line_color = from_eax();
}

void map_thick_vertical_right_line_inputs(void)
{
    eax(from_ecx() + 321);
    edx(from_edi());
    ecx(from_ebp());
}

void map_thick_vertical_left_line_prefix(void)
{
    volatile MapLineFrame frame;
    edx(frame.line_color);
    ebx(frame.second_x);
    eax(frame.first_x);
    ecx(from_ebp());
}

void map_thick_vertical_left_line_inputs(void)
{
    ebx(from_ebx() + 319);
    eax(from_eax() + 319);
    edx(from_edi());
}

void map_main_wall_line_reset(void)
{
    volatile MapLineFrame frame;
    ecx(frame.marker_y2);
    ebx(frame.marker_x2);
    edi(frame.marker_y);
    eax(0);
}

#pragma aux map_main_wall_line_first_x value [ebp];
Dword map_main_wall_line_first_x(void)
{
    volatile MapLineFrame frame;
    return frame.marker_x;
}

void map_main_wall_line_center_inputs(void)
{
    volatile MapLineFrame frame;
    al(frame.wall_color);
    ecx(from_ecx() + 200);
    ebx(from_ebx() + 320);
    edi(from_edi() + 200);
}

#pragma aux map_main_wall_line_center_first_x value [ebp];
Dword map_main_wall_line_center_first_x(void)
{
    return from_ebp() + 320;
}

void map_main_wall_line_start(void)
{
    edx(from_edi());
    eax(from_ebp());
}

void map_draw_wall_line(void)
{
    volatile MapLineFrame frame;
    drawline16(from_eax(), from_edx(), from_ebx(), from_ecx(), frame.wall_color);
}
