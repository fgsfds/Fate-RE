/* Draw selected wall markers in the planar map editor. */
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
    Dword before_wall[9];
    Dword wall_index, projected_x, projected_y;
    Dword before_color[7];
    unsigned char color;
} MapMarkerFrame;

extern const volatile unsigned char frame_count, show_2d_walls[], pow2char[];
extern const volatile short highlighted_point, wall_selection_mode;
extern const volatile Dword pageoffset;
extern unsigned char cl(unsigned char), dl(unsigned char), bl(unsigned char);
extern unsigned char from_cl(void), from_dl(void), from_al(void);
extern unsigned short ax(unsigned short), dx(unsigned short), from_ax(void), from_dx(void);
#pragma aux cl = "" parm [cl] value [cl] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux from_cl = "" value [cl] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];

extern unsigned outpw(unsigned, unsigned);
#pragma intrinsic(outpw);

int map_marker_matches_highlighted_point(void)
{
    volatile MapMarkerFrame frame;
    cl(2);
    dl(frame_count);
    dl(from_dl() & from_cl());
    ebx(highlighted_point);
    dl(from_dl() << (from_cl() & 7));
    frame.color = from_cl();
    dl(from_dl() + from_cl());
    ecx(frame.wall_index);
    return from_ebx() == from_ecx();
}

int map_marker_uses_wall_selection(void)
{
    return wall_selection_mode > 0;
}

int map_marker_wall_is_selected(void)
{
    eax(from_ecx());
    eax((Coord)from_eax() >> 3);
    ebx(0);
    bl(show_2d_walls[from_eax()]);
    eax(from_ecx());
    eax(from_eax() & 7);
    al(pow2char[from_eax()]);
    eax(from_eax() & 255);
    return (from_ebx() & from_eax()) != 0;
}

void map_marker_set_highlight_color(void)
{
    volatile MapMarkerFrame frame;
    frame.color = from_dl();
}

void map_marker_vga_address(void)
{
    volatile MapMarkerFrame frame;
    eax(frame.projected_y);
    eax(from_eax() + 200);
    ebx(frame.projected_x);
    eax(from_eax() * 5);
    ebx(from_ebx() + 320);
    eax(from_eax() << 7);
    edi(pageoffset);
    ebx(from_ebx() + from_eax());
    eax(0);
    ebx(from_ebx() + from_edi());
    al(frame.color);
}

#define MARKER_PIXEL(name, offset) \
    void map_marker_##name(void) { edi(from_ebx() + (offset)); }

MARKER_PIXEL(top_left, -1282)
MARKER_PIXEL(top_left_middle, -1281)
MARKER_PIXEL(top_middle, -1280)
MARKER_PIXEL(top_right_middle, -1279)
MARKER_PIXEL(top_right, -1278)
MARKER_PIXEL(bottom_left, 1278)
MARKER_PIXEL(bottom_left_middle, 1279)
MARKER_PIXEL(bottom_middle, 1280)
MARKER_PIXEL(bottom_right_middle, 1281)
MARKER_PIXEL(bottom_right, 1282)
MARKER_PIXEL(upper_left, -642)
MARKER_PIXEL(middle_left, -2)
MARKER_PIXEL(lower_left, 638)
MARKER_PIXEL(upper_right, -638)
MARKER_PIXEL(middle_right, 2)
MARKER_PIXEL(lower_right, 642)

void map_marker_vga_set_reset_color(void)
{
    outpw(from_dx(), from_ax());
}

void map_marker_vga_bit_mask_index(void)
{
    ecx(from_edi());
}

void map_marker_vga_bit_mask_word(void)
{
    eax(0x8008);
}

void map_marker_vga_controller_port(void)
{
    edx((from_edx() & 0xffff0000UL) | 0x3ce);
}

void map_marker_vga_color_word(void)
{
    eax((from_eax() & 0xffff0000UL) | (unsigned short)(from_ax() << 8));
}

void map_marker_vga_latch_pixel(void)
{
    edi(from_edi() >> 3);
    outpw(from_dx(), from_ax());
    cl(*(const volatile unsigned char *)(from_edi() + 0xa0000));
    *(volatile unsigned char *)(from_edi() + 0xa0000) = from_al();
}

#pragma aux map_marker_read_wall_index value [ebp];
Dword map_marker_read_wall_index(void)
{
    volatile MapMarkerFrame frame;
    return frame.wall_index;
}

#pragma aux map_marker_previous_wall value [ebp];
Dword map_marker_previous_wall(void)
{
    return from_ebp() - 1;
}

void map_marker_previous_wall_address(void)
{
    volatile MapMarkerFrame frame;
    esi(from_esi() - 32);
    frame.wall_index = from_ebp();
}

int map_marker_has_walls_left(void)
{
    volatile MapMarkerFrame frame;
    ebx(frame.wall_index);
    return (Coord)from_ebx() >= 0;
}
