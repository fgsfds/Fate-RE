typedef unsigned long Dword;

typedef struct {
    Dword saved04, camera_y, camera_x;
    Dword scratch10[5], orientation_y, item_index, viewport_y, arrow_x_plus, viewport_x, scratch38[2], first_proj_x, scratch44, first_proj_y, scratch4c[10], sector_index, sprite_x, sprite_y;
    Dword y_basis0, y_basis1, x_basis0, x_basis1;
    Dword second_y, second_x, sprite_width, first_x, first_y, sprite_angle, delta_y;
    unsigned char color;
} OverlayProjectionFrame;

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
#pragma aux eax = parm [eax] modify exact [];
#pragma aux ebx = parm [ebx] modify exact [];
#pragma aux ecx = parm [ecx] modify exact [];
#pragma aux edx = parm [edx] modify exact [];
#pragma aux esi = parm [esi] modify exact [];
#pragma aux edi = parm [edi] modify exact [];
extern const volatile Dword presentation_width, presentation_height;
extern void dl(unsigned char), push_wall_sprite_color(Dword);
#pragma aux dl = parm [dl] modify exact [];
#pragma aux push_wall_sprite_color = "" parm routine [] modify exact [];

void overlay_wall_sprite_width(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_width modify exact [ebx];
void overlay_wall_sprite_width(volatile OverlayProjectionFrame frame)
{
    ebx(frame.sprite_width);
}

void overlay_wall_sprite_save_first_x(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_save_first_x modify exact [eax];
void overlay_wall_sprite_save_first_x(volatile OverlayProjectionFrame frame)
{
    eax(from_ecx());
    frame.first_x = from_ebp();
}

void overlay_wall_sprite_save_second_x(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_save_second_x modify exact [eax ebx edx];
void overlay_wall_sprite_save_second_x(volatile OverlayProjectionFrame frame)
{
    ebx(frame.sprite_angle);
    edx(from_eax() + from_ebp());
    eax(from_esi());
    frame.second_x = from_edx();
}

void overlay_wall_sprite_start_vertical(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_start_vertical modify exact [ebx ecx edx];
void overlay_wall_sprite_start_vertical(volatile OverlayProjectionFrame frame)
{
    ecx(from_ebp());
    edx(frame.first_y);
    ebx(frame.sprite_width);
}

void overlay_wall_sprite_save_first_y(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_save_first_y modify exact [eax edx];
void overlay_wall_sprite_save_first_y(volatile OverlayProjectionFrame frame)
{
    edx(from_edx() - from_eax());
    eax(from_esi());
    frame.first_y = from_edx();
}

void overlay_wall_sprite_project_first_x(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_project_first_x modify exact [eax ebx ecx edx esi];
void overlay_wall_sprite_project_first_x(volatile OverlayProjectionFrame frame)
{
    edx(frame.first_y);
    ebx(frame.camera_x);
    esi(frame.camera_y);
    edx(from_edx() + from_eax());
    eax(frame.first_y);
    ecx(from_ecx() - from_ebx());
    eax(from_eax() - from_esi());
    ebx(frame.x_basis1);
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0UL - from_esi());
    eax(from_ecx());
    frame.second_y = from_edx();
}

void overlay_wall_sprite_project_first_y(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_project_first_y modify exact [eax ebx ecx esi edi];
void overlay_wall_sprite_project_first_y(volatile OverlayProjectionFrame frame)
{
    edi(frame.y_basis0);
    ebx(frame.y_basis1);
    frame.first_proj_x = from_eax();
    esi(from_ecx());
    eax(frame.delta_y);
    ecx(frame.second_x);
}

void overlay_wall_sprite_project_second_x(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_project_second_x modify exact [eax ebx ecx esi edi];
void overlay_wall_sprite_project_second_x(volatile OverlayProjectionFrame frame)
{
    edi(frame.camera_x);
    ebx(frame.x_basis1);
    frame.first_proj_y = from_eax();
    eax(frame.second_y);
    ecx(from_ecx() - from_edi());
    eax(from_eax() - from_ebp());
    edi(frame.x_basis0);
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0UL - from_esi());
    eax(from_ecx());
}

void overlay_wall_sprite_project_second_y(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_project_second_y modify exact [eax ebx esi edi];
void overlay_wall_sprite_project_second_y(volatile OverlayProjectionFrame frame)
{
    frame.second_x = from_eax();
    edi(frame.y_basis0);
    ebx(frame.y_basis1);
    eax(frame.delta_y);
    esi(from_ecx());
}

void overlay_wall_sprite_push_color(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_push_color modify exact [edx];
void overlay_wall_sprite_push_color(volatile OverlayProjectionFrame frame)
{
    edx(0);
    dl(frame.color);
    push_wall_sprite_color(from_edx());
}

typedef struct {
    Dword outgoing_color;
    OverlayProjectionFrame frame;
} OverlayWallCallFrame;

void overlay_wall_sprite_center_endpoints(volatile OverlayWallCallFrame);
#pragma aux overlay_wall_sprite_center_endpoints modify exact [eax ebx ecx edx esi edi];
void overlay_wall_sprite_center_endpoints(volatile OverlayWallCallFrame call)
{
    edx(presentation_height);
    edx(from_edx() << 11);
    call.frame.second_y = from_eax();
    ecx(from_eax() + from_edx());
    esi(call.frame.first_proj_y);
    eax(presentation_width);
    edi(call.frame.first_proj_x);
    eax(from_eax() << 11);
    edx(from_edx() + from_esi());
    ebx(from_eax() + from_ebp());
    eax(from_eax() + from_edi());
}
