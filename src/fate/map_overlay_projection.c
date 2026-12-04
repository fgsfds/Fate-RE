typedef unsigned long Dword;

typedef struct {
    Dword saved04, camera_y, camera_x;
    Dword scratch10[28];
    Dword y_basis0, y_basis1, x_basis0, x_basis1;
    Dword second_y, second_x, scratch98, first_x, first_y, paired_wall, delta_y;
    unsigned char color;
} OverlayProjectionFrame;

typedef struct {
    Dword x, y;
    short point2;
} WallPoint;

extern Dword from_eax(void), from_ebx(void), from_ecx(void), from_edx(void),
    from_esi(void), from_edi(void), from_ebp(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ebx = "" value [ebx] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_edi = "" value [edi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];

extern void eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword), edi(Dword);
extern void al(unsigned char);
#pragma aux eax = parm [eax] modify exact [];
#pragma aux ebx = parm [ebx] modify exact [];
#pragma aux ecx = parm [ecx] modify exact [];
#pragma aux edx = parm [edx] modify exact [];
#pragma aux esi = parm [esi] modify exact [];
#pragma aux edi = parm [edi] modify exact [];
#pragma aux al = parm [al] modify exact [];

extern const volatile unsigned char world_walls[];
extern const volatile Dword presentation_width, presentation_height;
/* The line rasterizer consumes a four-byte stack slot for its color. */
extern void drawline256_stack_color(long, long, long, long, Dword);
#pragma aux drawline256_stack_color "drawline256_" parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

void overlay_first_wall_point(volatile OverlayProjectionFrame);
#pragma aux overlay_first_wall_point modify exact [eax ebx ecx esi edi];
void overlay_first_wall_point(volatile OverlayProjectionFrame frame)
{
    const volatile WallPoint *wall = (const volatile WallPoint *)from_ebp();
    esi(frame.camera_x);
    edi(frame.camera_y);
    ebx(frame.x_basis1);
    ecx(wall->x);
    eax(wall->y);
    ecx(from_ecx() - from_esi());
    eax(from_eax() - from_edi());
    edi(frame.x_basis0);
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0UL - from_esi());
    eax(from_ecx());
}

void overlay_first_screen_x(volatile OverlayProjectionFrame);
#pragma aux overlay_first_screen_x modify exact [eax ebx edx esi edi];
void overlay_first_screen_x(volatile OverlayProjectionFrame frame)
{
    edx(presentation_width);
    edi(frame.y_basis0);
    edx(from_edx() << 11);
    ebx(frame.y_basis1);
    eax(from_eax() + from_edx());
    esi(from_ecx());
    frame.first_x = from_eax();
    eax(frame.delta_y);
}

void overlay_second_wall_point(volatile OverlayProjectionFrame);
#pragma aux overlay_second_wall_point modify exact [eax ebx ecx edx esi edi];
void overlay_second_wall_point(volatile OverlayProjectionFrame frame)
{
    const volatile WallPoint *wall = (const volatile WallPoint *)from_ebp();
    const volatile WallPoint *second;
    edx(presentation_height);
    edx(from_edx() << 11);
    eax(from_eax() + from_edx());
    frame.first_y = from_eax();
    eax((long)wall->point2);
    eax(from_eax() << 5);
    ebx(frame.camera_y);
    eax((Dword)world_walls + from_eax());
    edi(frame.x_basis0);
    edx(frame.camera_x);
    second = (const volatile WallPoint *)from_eax();
    ecx(second->x);
    eax(second->y);
    ecx(from_ecx() - from_edx());
    eax(from_eax() - from_ebx());
    ebx(frame.x_basis1);
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0UL - from_esi());
    eax(from_ecx());
}

void overlay_second_screen_x(volatile OverlayProjectionFrame);
#pragma aux overlay_second_screen_x modify exact [eax ebx edx esi edi];
void overlay_second_screen_x(volatile OverlayProjectionFrame frame)
{
    edx(presentation_width);
    edi(frame.y_basis0);
    edx(from_edx() << 11);
    ebx(frame.y_basis1);
    eax(from_eax() + from_edx());
    esi(from_ecx());
    frame.second_x = from_eax();
    eax(frame.delta_y);
}

void overlay_draw_wall_line(volatile OverlayProjectionFrame);
#pragma aux overlay_draw_wall_line modify exact [eax ebx ecx edx];
void overlay_draw_wall_line(volatile OverlayProjectionFrame frame)
{
    edx(presentation_height);
    edx(from_edx() << 11);
    eax(from_eax() + from_edx());
    frame.second_y = from_eax();
    eax(0);
    ebx(frame.second_x);
    al(frame.color);
    edx(frame.first_y);
    drawline256_stack_color(frame.first_x, from_edx(), from_ebx(), frame.second_y, from_eax());
}
