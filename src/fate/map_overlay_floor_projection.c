typedef unsigned long Dword;

typedef struct {
    Dword saved04, camera_y, camera_x;
    Dword repeat_y, repeat_x, tile_height, tile_width, sprite_cosine, orientation_y, item_index, viewport_y, arrow_x_plus, viewport_x, scratch38[3], corner2_y, scratch48, corner2_x, corner3_x, corner3_y, scratch58, third_display_x, first_display_y, fourth_display_x, first_display_x, third_display_y, second_display_x, sector_index, sprite_x, sprite_y;
    Dword y_basis0, y_basis1, x_basis0, x_basis1;
    Dword second_y, second_x, edge_length, first_x, first_y, perpendicular_step, delta_y;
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
void overlay_finish_second_floor_x(volatile OverlayProjectionFrame);
#pragma aux overlay_finish_second_floor_x modify exact [eax ebx ecx esi edi];
void overlay_finish_second_floor_x(volatile OverlayProjectionFrame frame)
{
    edi(frame.y_basis0);
    ebx(frame.y_basis1);
    frame.second_display_x = from_eax();
    frame.second_x = from_eax();
    esi(from_ecx());
    eax(frame.delta_y);
    ecx(frame.corner2_x);
}

void overlay_floor_load_camera(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_load_camera modify exact [ebx edx edi];
void overlay_floor_load_camera(volatile OverlayProjectionFrame frame)
{
    edi(frame.camera_x);
    edx(frame.camera_y);
    ebx(frame.x_basis1);
}

void overlay_floor_project_third_x(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_project_third_x modify exact [eax ecx esi edi];
void overlay_floor_project_third_x(volatile OverlayProjectionFrame frame)
{
    frame.second_y = from_eax();
    eax(frame.corner2_y);
    ecx(from_ecx() - from_edi());
    eax(from_eax() - from_edx());
    edi(frame.x_basis0);
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0UL - from_esi());
    eax(from_ecx());
}

void overlay_floor_project_third_y(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_project_third_y modify exact [eax ebx ecx esi edi];
void overlay_floor_project_third_y(volatile OverlayProjectionFrame frame)
{
    edi(frame.y_basis0);
    ebx(frame.y_basis1);
    frame.third_display_x = from_eax();
    esi(from_ecx());
    eax(frame.delta_y);
    ecx(frame.corner3_x);
}

void overlay_floor_project_fourth_x(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_project_fourth_x modify exact [eax ebx ecx esi edi];
void overlay_floor_project_fourth_x(volatile OverlayProjectionFrame frame)
{
    ebx(frame.camera_x);
    esi(frame.camera_y);
    edi(frame.x_basis0);
    frame.third_display_y = from_eax();
    eax(frame.corner3_y);
    ecx(from_ecx() - from_ebx());
    eax(from_eax() - from_esi());
    ebx(frame.x_basis1);
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0UL - from_esi());
    eax(from_ecx());
}

void overlay_floor_project_fourth_y(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_project_fourth_y modify exact [eax ebx esi edi];
void overlay_floor_project_fourth_y(volatile OverlayProjectionFrame frame)
{
    frame.fourth_display_x = from_eax();
    edi(frame.y_basis0);
    ebx(frame.y_basis1);
    eax(frame.delta_y);
    esi(from_ecx());
}
