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
extern const volatile Dword presentation_width, presentation_height;
extern void push_floor_color(Dword);
#pragma aux push_floor_color = "" parm routine [] modify exact [];

typedef struct {
    Dword outgoing_color;
    OverlayProjectionFrame frame;
} OverlayFloorLineFrame;

void overlay_floor_line_one(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_line_one modify exact [eax ebx ecx edx esi edi];
void overlay_floor_line_one(volatile OverlayProjectionFrame frame)
{
    esi(frame.color);
    edi(from_eax());
    eax(presentation_width);
    ebx(frame.second_display_x);
    eax(from_eax() << 11);
    edx(presentation_height);
    ebx(from_ebx() + from_eax());
    edx(from_edx() << 11);
    frame.viewport_x = from_ebx();
    ebx(frame.first_display_y);
    ecx(from_edx() + from_ebp());
    edx(from_edx() + from_ebx());
    ebx(frame.first_display_x);
    push_floor_color(from_esi());
}

void overlay_floor_line_one_finish(volatile OverlayFloorLineFrame);
#pragma aux overlay_floor_line_one_finish modify exact [eax ebx];
void overlay_floor_line_one_finish(volatile OverlayFloorLineFrame call)
{
    eax(from_eax() + from_ebx());
    ebx(call.frame.viewport_x);
}

void overlay_floor_line_two_color(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_line_two_color modify exact [eax ebx ecx];
void overlay_floor_line_two_color(volatile OverlayProjectionFrame frame)
{
    ecx(frame.third_display_y);
    eax(presentation_height);
    ebx(frame.third_display_x);
    eax(from_eax() << 11);
    push_floor_color(from_esi());
}

void overlay_floor_line_two_center(volatile OverlayFloorLineFrame);
#pragma aux overlay_floor_line_two_center modify exact [eax ecx edx];
void overlay_floor_line_two_center(volatile OverlayFloorLineFrame call)
{
    call.frame.viewport_x = from_eax();
    ecx(from_ecx() + from_eax());
    eax(presentation_width);
    edx(call.frame.viewport_x);
    eax(from_eax() << 11);
    edx(from_edx() + from_ebp());
}

void overlay_floor_line_two_finish(void);
#pragma aux overlay_floor_line_two_finish modify exact [eax ebx];
void overlay_floor_line_two_finish(void)
{
    ebx(from_ebx() + from_eax());
    eax(from_eax() + from_ebp());
}

void overlay_floor_line_three_load(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_line_three_load modify exact [eax ebx edx];
void overlay_floor_line_three_load(volatile OverlayProjectionFrame frame)
{
    ebx(frame.fourth_display_x);
    edx(frame.third_display_y);
    eax(presentation_height);
}

void overlay_floor_line_three_color(void)
{
    push_floor_color(from_esi());
    eax(from_eax() << 11);
}

void overlay_floor_line_three_finish(volatile OverlayFloorLineFrame);
#pragma aux overlay_floor_line_three_finish modify exact [eax ebx ecx edx];
void overlay_floor_line_three_finish(volatile OverlayFloorLineFrame call)
{
    ecx(from_edi() + from_eax());
    edx(from_edx() + from_eax());
    eax(call.frame.third_display_x);
    ebx(from_ebx() + from_ebp());
    eax(from_eax() + from_ebp());
}

void overlay_floor_line_four_color(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_line_four_color modify exact [eax ebx ecx edx];
void overlay_floor_line_four_color(volatile OverlayProjectionFrame frame)
{
    ecx(frame.first_display_y);
    ebx(frame.first_display_x);
    edx(presentation_height);
    eax(presentation_width);
    push_floor_color(from_esi());
}

void overlay_floor_line_four_finish(volatile OverlayFloorLineFrame);
#pragma aux overlay_floor_line_four_finish modify exact [eax ebx ecx edx esi];
void overlay_floor_line_four_finish(volatile OverlayFloorLineFrame call)
{
    esi(call.frame.fourth_display_x);
    edx(from_edx() << 11);
    eax(from_eax() << 11);
    ecx(from_ecx() + from_edx());
    ebx(from_ebx() + from_eax());
    edx(from_edx() + from_edi());
    eax(from_eax() + from_esi());
}


Dword overlay_floor_line_three_y(Dword, Dword);
#pragma aux overlay_floor_line_three_y parm [edi] [eax] value [ecx] modify exact [ecx];
Dword overlay_floor_line_three_y(Dword corner_y, Dword view_y)
{
    return corner_y + view_y;
}
