/* Project sprite arrows and the 2D camera crosshair. */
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
    Dword zoom;
    short player_angle;
    unsigned short unused_angle;
    unsigned char before_sector[0x1c];
    Dword sector, projected_x, projected_y, arrow_x, arrow_y;
    Dword sprite_y, sprite_x, arrow_color, screen_y, screen_x;
    unsigned char color;
} MapArrowFrame;

typedef struct {
    Dword pushed_color;
    MapArrowFrame map;
} MapArrowWithColor;

extern const volatile short sprite_angle[], sprite_cstat[], sintable[], nextspritsect[], numsectors;
extern unsigned char ah(unsigned char), from_ah(void);
extern short ax(short), from_ax(void);
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];

#define SPRITE_AXIS(name, offset) \
    void map_sprite_##name##_inputs(void) \
    { \
        volatile MapArrowFrame frame; \
        eax(*(const volatile short *)((const volatile unsigned char *)sprite_angle + from_esi())); \
        eax(from_eax() + (offset)); \
        eax(from_eax() & 2047); \
        ax(sintable[from_eax()]); \
        ebx(frame.zoom); \
        eax(from_ax()); \
    }

SPRITE_AXIS(arrow_x, 2560)
SPRITE_AXIS(arrow_y, 2048)

#define CAMERA_AXIS(name, offset) \
    void map_camera_##name##_inputs(void) \
    { \
        volatile MapArrowFrame frame; \
        eax(from_ecx() + (offset)); \
        eax(from_eax() & 2047); \
        ax(sintable[from_eax()]); \
        ebx(frame.zoom); \
        eax(from_ax()); \
    }

CAMERA_AXIS(crosshair_x, 2560)
CAMERA_AXIS(crosshair_y, 2048)

void map_arrow_prepare_projection_dividend(void)
{
    edx(from_eax());
    ebx(768);
    edx((Coord)from_edx() >> 31);
}

void map_arrow_scale_to_marker_length(void)
{
    eax((Coord)from_eax() / (Coord)from_ebx());
}

void map_sprite_save_arrow_x(void)
{
    volatile MapArrowFrame frame;
    frame.arrow_x = from_eax();
}

void map_sprite_save_arrow_y(void)
{
    volatile MapArrowFrame frame;
    frame.arrow_y = from_eax();
}

int map_sprite_has_thick_arrow(void)
{
    ax(*(const volatile short *)((const volatile unsigned char *)sprite_cstat + from_esi()));
    al(0);
    ah(from_ah() & 1);
    eax(from_ax());
    return (Coord)from_eax() > 0;
}

int map_sprite_arrow_is_more_vertical(void)
{
    volatile MapArrowFrame frame;
    edx(frame.arrow_x);
    edi(frame.screen_y);
    ebx(frame.arrow_y);
    eax(*(const volatile short *)((const volatile unsigned char *)sprite_angle + from_esi()));
    esi(frame.screen_x);
    eax(from_eax() + 256);
    edi(from_edi() + from_ebx());
    esi(from_esi() + from_edx());
    return (from_ah() & 2) != 0;
}

#pragma aux map_sprite_next_in_sector value [ebp];
Coord map_sprite_next_in_sector(void)
{
    return nextspritsect[from_ebp()];
}

int map_sprite_sector_has_sprites(void)
{
    return (Coord)from_ebp() >= 0;
}

void map_sprite_next_sector(void)
{
    volatile MapArrowFrame frame;
    ++frame.sector;
}

int map_more_sprite_sectors(void)
{
    volatile MapArrowFrame frame;
    edx(frame.sector);
    eax(numsectors);
    return (Coord)from_eax() > (Coord)from_edx();
}

void map_camera_read_crosshair_angle(void)
{
    volatile MapArrowFrame frame;
    ecx(frame.player_angle);
}

void map_camera_save_crosshair_x(void)
{
    volatile MapArrowFrame frame;
    frame.projected_x = from_eax();
}

void map_camera_crosshair_first_line_prefix(void)
{
    volatile MapArrowFrame frame;
    edi(frame.projected_x);
    ecx(200);
}

void map_camera_crosshair_first_line(void)
{
    volatile MapArrowWithColor frame;
    ebx(320);
    frame.map.projected_y = from_eax();
    ecx(from_ecx() - from_eax());
    esi(from_eax() + 200);
    ebx(from_ebx() - from_edi());
    edi(from_edi() + 320);
    edx(from_esi());
    eax(from_edi());
}

#pragma aux map_camera_crosshair_save_x value [ebp];
Dword map_camera_crosshair_save_x(void)
{
    volatile MapArrowWithColor frame;
    return frame.map.projected_x;
}

void map_camera_crosshair_second_line(void)
{
    volatile MapArrowWithColor frame;
    ecx(200);
    ebx(frame.map.projected_y);
    edx(from_esi());
    eax(from_edi());
    ebx(from_ebx() + 320);
    ecx(from_ecx() - from_ebp());
}

void map_camera_crosshair_third_line(void)
{
    volatile MapArrowWithColor frame;
    ebx(320);
    eax(frame.map.projected_y);
    ecx(from_ebp() + 200);
    edx(from_esi());
    ebx(from_ebx() - from_eax());
    eax(from_edi());
}

void map_sprite_arrow_upper_line_prefix(void)
{
    volatile MapArrowFrame frame;
    edx(frame.arrow_color);
    eax(frame.screen_x);
    ecx(from_edi() - 1);
}

void map_sprite_arrow_upper_line_inputs(void)
{
    volatile MapArrowWithColor frame;
    edx(frame.map.sprite_y);
    ebx(from_esi());
    edx(from_edx() + 199);
}

void map_sprite_arrow_lower_line_prefix(void)
{
    volatile MapArrowFrame frame;
    ebx(frame.arrow_color);
    edx(frame.sprite_y);
    eax(frame.screen_x);
    ecx(from_edi() + 1);
}

void map_sprite_arrow_lower_line_inputs(void)
{
    edx(from_edx() + 201);
    ebx(from_esi());
}

void map_sprite_arrow_left_line_prefix(void)
{
    volatile MapArrowFrame frame;
    ecx(frame.arrow_color);
    eax(frame.sprite_x);
    edx(frame.screen_y);
    ebx(from_esi() - 1);
}

void map_sprite_arrow_left_line_inputs(void)
{
    eax(from_eax() + 319);
    ecx(from_edi());
}

void map_sprite_arrow_right_line_prefix(void)
{
    volatile MapArrowFrame frame;
    eax(frame.arrow_color);
    edx(frame.screen_y);
    ebx(from_esi() + 1);
}

void map_sprite_arrow_right_line_inputs(void)
{
    volatile MapArrowWithColor frame;
    eax(frame.map.sprite_x);
    ecx(from_edi());
    eax(from_eax() + 321);
}

void map_sprite_arrow_brighten_center(void)
{
    volatile MapArrowFrame frame;
    frame.color += 8;
}

void map_sprite_arrow_middle_line_prefix(void)
{
    volatile MapArrowFrame frame;
    edx(frame.projected_y);
    eax(0);
    ecx(frame.arrow_y);
    al(frame.color);
    ebx(frame.arrow_x);
}

void map_sprite_arrow_middle_line_inputs(void)
{
    volatile MapArrowWithColor frame;
    eax(frame.map.projected_x);
    edx(from_edx() + 200);
    eax(from_eax() + 320);
    ecx(from_ecx() + from_edx());
    ebx(from_ebx() + from_eax());
}
