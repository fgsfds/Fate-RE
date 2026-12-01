/* Select and project sprite markers for the 2D map. */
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
    Dword zoom, sine, center_y, center_x, other[5];
    Dword index, projected_x, projected_y, unused_30, unused_34;
    Dword sprite_y, sprite_x, saved_color, screen_y, screen_x;
    unsigned char color;
} MapSpriteFrame;

extern const volatile Dword pageoffset, ydim16;
extern const volatile short editstatus, highlighted_point, wall_selection_mode, sprite_chain_head[];
extern const volatile unsigned char show_2d_sprites[], pow2char[], frame_count;
extern const volatile unsigned char sprites[], sprite_y[], sprite_cstat[];
extern unsigned char ah(unsigned char), bl(unsigned char), ch(unsigned char), dh(unsigned char), dl(unsigned char);
extern unsigned char from_ch(void), from_dh(void), from_dl(void), from_al(void);
extern short ax(short), from_ax(void);
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
#pragma aux ch = "" parm [ch] value [ch] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux from_ch = "" value [ch] modify exact [];
#pragma aux from_dh = "" value [dh] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];

void map_sprite_read_zoom(void)
{
    volatile MapSpriteFrame frame;
    ecx(frame.zoom);
}

int map_sprite_zoom_shows_markers(void)
{
    return (Coord)from_ecx() >= 256;
}

int map_sprite_editor_open(void)
{
    return editstatus != 0;
}

void map_sprite_initialize_sectors(void)
{
    volatile MapSpriteFrame frame;
    esi(0);
    frame.index = from_esi();
}

#pragma aux map_sprite_first_in_sector value [ebp];
Coord map_sprite_first_in_sector(void)
{
    return sprite_chain_head[from_edx()];
}

int map_sprite_in_editor(void)
{
    eax(editstatus);
    return from_eax() == 1;
}

int map_sprite_is_visible(void)
{
    eax(from_ebp());
    eax((Coord)from_eax() >> 3);
    edx(0);
    dl(show_2d_sprites[from_eax()]);
    eax(from_ebp());
    eax(from_eax() & 7);
    al(pow2char[from_eax()]);
    eax(from_eax() & 255);
    return (from_edx() & from_eax()) != 0;
}

int map_sprite_blocks_movement(void)
{
    volatile MapSpriteFrame frame;
    eax(from_ebp() * 44);
    ax(*(const volatile short *)(sprite_cstat + from_eax()));
    ah(0);
    al(from_al() & 1);
    ch(3);
    eax(from_ax());
    frame.color = from_ch();
    return (Coord)from_eax() > 0;
}

void map_sprite_set_blocked_color(void)
{
    volatile MapSpriteFrame frame;
    frame.color = 5;
}

int map_sprite_is_highlighted(void)
{
    volatile MapSpriteFrame frame;
    dl(frame_count);
    dl(from_dl() & 2);
    dl(from_dl() << 2);
    ebx(highlighted_point);
    dh(frame.color);
    ecx(from_ebp() + 16384);
    dl(from_dl() + from_dh());
    return from_ecx() == from_ebx();
}

int map_sprite_uses_wall_selection(void)
{
    return wall_selection_mode > 0;
}

int map_sprite_in_selection(void)
{
    eax(from_ebp());
    eax((Coord)from_eax() >> 3);
    ebx(0);
    bl(show_2d_sprites[from_eax()]);
    eax(from_ebp());
    eax(from_eax() & 7);
    al(pow2char[from_eax()]);
    eax(from_eax() & 255);
    return (from_ebx() & from_eax()) != 0;
}

void map_sprite_set_highlighted_color(void)
{
    volatile MapSpriteFrame frame;
    frame.color = from_dl();
}

void map_sprite_scale_x_inputs(void)
{
    volatile MapSpriteFrame frame;
    esi(from_ebp() * 44);
    ecx(frame.center_x);
    eax(*(const volatile Dword *)(sprites + from_esi()));
    ebx(frame.zoom);
    eax(from_eax() - from_ecx());
    edi(frame.center_y);
}

void map_sprite_scale_y_inputs(void)
{
    volatile MapSpriteFrame frame;
    frame.sprite_x = from_eax();
    frame.projected_x = from_eax();
    eax(*(const volatile Dword *)(sprite_y + from_esi()));
    eax(from_eax() - from_edi());
}

int map_sprite_screen_x_in_bounds(void)
{
    volatile MapSpriteFrame frame;
    frame.sprite_y = from_eax();
    frame.projected_y = from_eax();
    eax(frame.sprite_x);
    eax(from_eax() + 320);
    frame.screen_x = from_eax();
    return (Coord)from_eax() >= 2;
}

int map_sprite_screen_x_not_past_right(void)
{
    return (Coord)from_eax() <= 637;
}

int map_sprite_screen_y_in_bounds(void)
{
    volatile MapSpriteFrame frame;
    eax(frame.sprite_y);
    eax(from_eax() + 200);
    frame.screen_y = from_eax();
    return (Coord)from_eax() >= 2;
}

int map_sprite_screen_y_not_past_bottom(void)
{
    volatile MapSpriteFrame frame;
    eax(ydim16);
    ecx(frame.screen_y);
    eax(from_eax() - 3);
    return (Coord)from_eax() >= (Coord)from_ecx();
}

void map_sprite_vga_position(void)
{
    volatile MapSpriteFrame frame;
    eax(from_ecx());
    edi(frame.screen_x);
    eax(from_eax() * 5);
    eax(from_eax() << 7);
    ebx(pageoffset);
    eax(from_eax() + from_edi());
    ebx(from_ebx() + from_eax());
    eax(0);
    al(frame.color);
}

#define SPRITE_PIXEL(name, offset) \
    void map_sprite_##name(void) { edi(from_ebx() + (offset)); }

SPRITE_PIXEL(lower_right_corner, 641)
SPRITE_PIXEL(lower_left_corner, 639)
SPRITE_PIXEL(upper_right_corner, -639)
SPRITE_PIXEL(upper_left_corner, -641)

void map_sprite_store_marker_color(void)
{
    volatile MapSpriteFrame frame;
    frame.saved_color = from_eax();
}
