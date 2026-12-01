/* Select visible walls and their colors for the 2D map. */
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

extern short ax(short);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
typedef struct {
    Dword x, y;
    short point2, next_wall, next_sector;
    unsigned short cstat;
    unsigned char material[16];
} MapWall;

typedef struct {
    Dword before_wall_index[9];
    Dword wall_index;
    Dword before_wall_color[9];
    unsigned char wall_color;
} MapFrame;

extern const volatile long qsetmode;
extern const volatile short editstatus, numwalls, selected_wall_index;
extern const volatile unsigned char frame_count, show_2d_walls[], pow2char[];
extern const volatile MapWall walls[];
extern short from_ax(void);
extern unsigned char ah(unsigned char), dh(unsigned char), bl(unsigned char), dl(unsigned char);
extern unsigned char from_al(void), from_bl(void), from_dh(void);
#pragma aux from_ax = "" value [ax] modify exact [];
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_bl = "" value [bl] modify exact [];
#pragma aux from_dh = "" value [dh] modify exact [];

extern void faketimerhandler(void);
#pragma aux faketimerhandler modify exact [eax ebx ecx edx esi edi];

int map_uses_3d_video_mode(void)
{
    return qsetmode == 200;
}

int map_is_in_editor_mode(void)
{
    return editstatus != 0;
}

void map_tick_renderer(void)
{
    faketimerhandler();
}

void map_begin_wall_list(void)
{
    volatile MapFrame frame;
    eax(numwalls);
    eax(from_eax() - 1);
    esi(from_eax());
    esi(from_esi() << 5);
    frame.wall_index = from_eax();
    esi(from_esi() + (Dword)walls);
}

int map_wall_is_visible(void)
{
    eax(from_ebx());
    eax((Coord)from_eax() >> 3);
    edx(0);
    dl(show_2d_walls[from_eax()]);
    eax(from_ebx());
    eax(from_eax() & 7);
    al(pow2char[from_eax()]);
    eax(from_eax() & 255);
    return (from_edx() & from_eax()) != 0;
}

#pragma aux map_read_portal_wall value [ebp];
Coord map_read_portal_wall(void)
{
    return ((const volatile MapWall *)from_esi())->next_wall;
}

int map_wall_is_one_sided(void)
{
    return (Coord)from_ebp() < 0;
}

int map_portal_precedes_wall(void)
{
    return (Coord)from_ebp() < (Coord)from_ebx();
}

int map_portal_wall_is_already_visible(void)
{
    eax(from_ebp());
    eax((Coord)from_eax() >> 3);
    edx(0);
    dl(show_2d_walls[from_eax()]);
    eax(from_ebp());
    eax(from_eax() & 7);
    al(pow2char[from_eax()]);
    eax(from_eax() & 255);
    edx(from_edx() & from_eax());
    return (Coord)from_edx() > 0;
}

int map_one_sided_wall_is_selected(void)
{
    volatile MapFrame frame;
    bl(7);
    ecx(frame.wall_index);
    eax(selected_wall_index);
    frame.wall_color = from_bl();
    return from_eax() == from_ecx();
}

void map_blink_one_sided_wall(void)
{
    volatile MapFrame frame;
    al(frame_count);
    al(from_al() & 2);
    al(from_al() << 2);
    al(from_al() + from_bl());
    frame.wall_color = from_al();
}

int map_wall_blocks_movement(void)
{
    volatile MapFrame frame;
    frame.wall_color = 4;
    ax(((const volatile MapWall *)from_esi())->cstat);
    ah(0);
    al(from_al() & 1);
    eax(from_ax());
    return from_eax() != 0;
}

void map_set_blocked_wall_color(void)
{
    volatile MapFrame frame;
    frame.wall_color = 5;
}

int map_portal_wall_is_selected(void)
{
    volatile MapFrame frame;
    edx(frame.wall_index);
    eax(selected_wall_index);
    return from_eax() == from_edx();
}

int map_has_selected_wall(void)
{
    return selected_wall_index >= 0;
}

int map_opposite_portal_wall_is_selected(void)
{
    eax(from_eax() << 5);
    eax(*(const volatile short *)((const volatile unsigned char *)&walls[0].next_wall + from_eax()));
    return from_eax() == from_edx();
}

void map_blink_portal_wall(void)
{
    volatile MapFrame frame;
    al(frame_count);
    al(from_al() & 2);
    dh(frame.wall_color);
    al(from_al() << 2);
    dh(from_dh() + from_al());
    frame.wall_color = from_dh();
}
