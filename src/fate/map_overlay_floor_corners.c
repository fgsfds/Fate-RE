typedef unsigned long Dword;

typedef struct {
    Dword saved04, camera_y, camera_x;
    Dword repeat_y, repeat_x, tile_height, tile_width, sprite_cosine, orientation_y, item_index, viewport_y, arrow_x_plus, viewport_x, scratch38[3], corner2_y, scratch48, corner2_x, corner3_x, corner3_y, scratch58[2], first_display_y, scratch64, first_display_x, scratch6c[2], sector_index, sprite_x, sprite_y;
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
void overlay_floor_sprite_begin_width(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_begin_width modify exact [eax ebx edx edi];
void overlay_floor_sprite_begin_width(volatile OverlayProjectionFrame frame)
{
    edx(frame.sprite_y);
    edi(frame.repeat_x);
    edx(from_edx() + from_eax());
    eax(frame.tile_width);
    eax(from_eax() * from_edi());
    frame.edge_length = from_eax();
    ebx(from_eax());
    eax(from_ecx());
    frame.first_y = from_edx();
}

void overlay_floor_sprite_store_second_x(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_store_second_x modify exact [eax edx];
void overlay_floor_sprite_store_second_x(volatile OverlayProjectionFrame frame)
{
    edx(frame.first_x);
    edx(from_edx() - from_eax());
    eax(frame.sprite_cosine);
    frame.second_x = from_edx();
}

void overlay_floor_sprite_load_origin_y(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_load_origin_y modify exact [edx];
void overlay_floor_sprite_load_origin_y(volatile OverlayProjectionFrame frame)
{
    edx(frame.first_y);
}

void overlay_floor_sprite_begin_height(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_begin_height modify exact [eax ebx edx];
void overlay_floor_sprite_begin_height(volatile OverlayProjectionFrame frame)
{
    edx(from_edx() + from_eax());
    eax(frame.tile_height);
    eax(from_eax() * from_ebp());
    frame.edge_length = from_eax();
    ebx(from_eax());
    eax(frame.sprite_cosine);
    frame.second_y = from_edx();
}

void overlay_floor_sprite_shift_x_corners(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_shift_x_corners modify exact [eax edx];
void overlay_floor_sprite_shift_x_corners(volatile OverlayProjectionFrame frame)
{
    frame.perpendicular_step = from_eax();
    eax(0UL - from_eax());
    frame.perpendicular_step = from_eax();
    eax(frame.second_x);
    edx(frame.perpendicular_step);
    eax(from_eax() + from_edx());
    frame.corner2_x = from_eax();
    eax(frame.first_x);
    eax(from_eax() + from_edx());
    frame.corner3_x = from_eax();
    eax(from_ecx());
}

void overlay_floor_sprite_shift_y_corner(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_shift_y_corner modify exact [eax ecx];
void overlay_floor_sprite_shift_y_corner(volatile OverlayProjectionFrame frame)
{
    frame.perpendicular_step = from_eax();
    ecx(from_eax());
    eax(frame.second_y);
    ecx(0UL - from_ecx());
    eax(from_eax() + from_ecx());
}

void overlay_floor_sprite_project_first_corner(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_project_first_corner modify exact [eax ebx ecx edx esi edi];
void overlay_floor_sprite_project_first_corner(volatile OverlayProjectionFrame frame)
{
    frame.corner2_y = from_eax();
    eax(frame.first_y);
    frame.perpendicular_step = from_ecx();
    eax(from_eax() + from_ecx());
    ecx(frame.first_x);
    frame.corner3_y = from_eax();
    ecx(from_ecx() - from_ebp());
    eax(frame.first_y);
    edx(frame.camera_y);
    edi(frame.x_basis0);
    eax(from_eax() - from_edx());
    ebx(frame.x_basis1);
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0UL - from_esi());
    eax(from_ecx());
}

void overlay_floor_sprite_first_corner_project_y(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_first_corner_project_y modify exact [eax ebx ecx esi edi];
void overlay_floor_sprite_first_corner_project_y(volatile OverlayProjectionFrame frame)
{
    edi(frame.y_basis0);
    ebx(frame.y_basis1);
    frame.first_display_x = from_eax();
    esi(from_ecx());
    eax(frame.delta_y);
    ecx(frame.second_x);
}

void overlay_floor_sprite_project_second_corner(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_project_second_corner modify exact [eax ebx ecx esi edi];
void overlay_floor_sprite_project_second_corner(volatile OverlayProjectionFrame frame)
{
    esi(frame.camera_y);
    edi(frame.x_basis0);
    frame.first_display_y = from_eax();
    eax(frame.second_y);
    ebx(frame.x_basis1);
    eax(from_eax() - from_esi());
    ecx(from_ecx() - from_ebp());
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0UL - from_esi());
    eax(from_ecx());
}
