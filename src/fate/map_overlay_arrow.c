typedef unsigned long Dword;

typedef struct {
    Dword saved04, camera_y, camera_x;
    Dword scratch10[6], item_index, viewport_y, arrow_x_plus, viewport_x, scratch38[16], sprite_x, sprite_y;
    Dword y_basis0, y_basis1, x_basis0, x_basis1;
    Dword second_y, second_x, scratch98, first_x, first_y, paired_wall, delta_y;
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
extern const volatile Dword presentation_width, presentation_height, overlay_aspect_scale;
extern void drawline256_stack_color(long, long, long, long, Dword);
#pragma aux drawline256_stack_color "drawline256_" parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

void overlay_load_arrow_y_scale(volatile OverlayProjectionFrame);
#pragma aux overlay_load_arrow_y_scale modify exact [eax ebx];
void overlay_load_arrow_y_scale(volatile OverlayProjectionFrame frame)
{
    ebx(overlay_aspect_scale);
    eax(frame.second_y);
}

void overlay_draw_arrow_first_edge(volatile OverlayProjectionFrame);
#pragma aux overlay_draw_arrow_first_edge modify exact [eax ebx ecx edx esi edi];
void overlay_draw_arrow_first_edge(volatile OverlayProjectionFrame frame)
{
    edx(presentation_height);
    esi(frame.first_y);
    edx(from_edx() << 11);
    esi(from_esi() + from_eax());
    frame.viewport_y = from_edx();
    ecx(from_edx() + from_esi());
    ebx(frame.second_x);
    edx(frame.first_x);
    edx(from_edx() + from_ebx());
    frame.arrow_x_plus = from_edx();
    edx(presentation_width);
    edx(from_edx() << 11);
    ebx(frame.arrow_x_plus);
    frame.viewport_x = from_edx();
    ebx(from_ebx() + from_edx());
    edx(frame.first_y);
    edx(from_edx() - from_eax());
    eax(from_edx());
    edx(frame.viewport_y);
    edx(from_edx() + from_eax());
    eax(frame.first_x);
    eax(from_eax() - frame.second_x);
    edi(frame.color);
    eax(from_eax() + frame.viewport_x);
    drawline256_stack_color(from_eax(), from_edx(), from_ebx(), from_ecx(), from_edi());
}

void overlay_draw_arrow_second_edge(volatile OverlayProjectionFrame);
#pragma aux overlay_draw_arrow_second_edge modify exact [eax ebx ecx edx];
void overlay_draw_arrow_second_edge(volatile OverlayProjectionFrame frame)
{
    eax(presentation_width);
    ebx(frame.arrow_x_plus);
    eax(from_eax() << 11);
    ebx(from_ebx() + from_eax());
    edx(presentation_height);
    frame.viewport_x = from_ebx();
    ebx(frame.first_y);
    edx(from_edx() << 11);
    ebx(from_ebx() + from_ebp());
    ecx(from_edx() + from_esi());
    edx(from_edx() + from_ebx());
    ebx(frame.first_x);
    ebx(from_ebx() - frame.second_y);
    eax(from_eax() + from_ebx());
    ebx(frame.viewport_x);
    drawline256_stack_color(from_eax(), from_edx(), from_ebx(), from_ecx(), from_edi());
}


/* Account for the color dword pushed before reloading the X endpoint. */
typedef struct {
    Dword color_slot;
    OverlayProjectionFrame frame;
} OverlayArrowCallFrame;

void overlay_reload_arrow_x(volatile OverlayArrowCallFrame);
#pragma aux overlay_reload_arrow_x modify exact [ebx];
void overlay_reload_arrow_x(volatile OverlayArrowCallFrame call)
{
    ebx(call.frame.viewport_x);
}

unsigned long overlay_add_arrow_y(unsigned long, unsigned long);
#pragma aux overlay_add_arrow_y parm [esi] [edx] value [ecx] modify exact [ecx];
unsigned long overlay_add_arrow_y(unsigned long center, unsigned long offset)
{
    return center + offset;
}
