typedef unsigned long Dword;

typedef struct {
    Dword saved04, camera_y, camera_x;
    Dword scratch10[6], item_index, viewport_y, arrow_x_plus, viewport_x, scratch38[15], sector_index, sprite_x, sprite_y;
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
extern const volatile unsigned char sector_visible_bits[];
extern const volatile Dword presentation_width, presentation_height;
extern const volatile short player_sprite[];
extern void bl(unsigned char);
#pragma aux bl = parm [bl] modify exact [];

extern void push_arrow_color(Dword);
#pragma aux push_arrow_color = "" parm routine [] modify exact [];

extern void overlay_continuation_33752(void);
#pragma aux overlay_continuation_33752 parm [] aborts modify exact [];

void overlay_prepare_third_arrow_edge(volatile OverlayProjectionFrame);
#pragma aux overlay_prepare_third_arrow_edge modify exact [eax ebx ecx edx esi];
void overlay_prepare_third_arrow_edge(volatile OverlayProjectionFrame frame)
{
    eax(presentation_height);
    eax(from_eax() << 11);
    ebx(frame.arrow_x_plus);
    ecx(from_esi() + from_eax());
    edx(presentation_width);
    esi(frame.first_y);
    push_arrow_color(from_edi());
}

/* The outgoing color occupies one additional stack dword at this placement. */
typedef struct {
    Dword color_slot;
    OverlayProjectionFrame frame;
} OverlayArrowTailFrame;

void overlay_finish_third_arrow_edge(volatile OverlayArrowTailFrame);
#pragma aux overlay_finish_third_arrow_edge modify exact [eax ebx edx esi edi];
void overlay_finish_third_arrow_edge(volatile OverlayArrowTailFrame tail)
{
    esi(from_esi() - from_ebp());
    edi(tail.frame.second_y);
    esi(from_esi() + from_eax());
    eax(tail.frame.first_x);
    edx(from_edx() << 11);
    eax(from_eax() + from_edi());
    ebx(from_ebx() + from_edx());
    eax(from_eax() + from_edx());
    edx(from_esi());
}

#pragma code_seg("CG32fb3")
void overlay_billboard_sector_visible(volatile OverlayProjectionFrame frame);
#pragma aux overlay_billboard_sector_visible modify exact [eax ebx ecx edx];
void overlay_billboard_sector_visible(volatile OverlayProjectionFrame frame)
{
    Dword bit;
    edx(frame.sector_index);
    bit = frame.sector_index;
    ecx(bit);
    ebx(0);
    edx((long)from_edx() >> 3);
    bit &= 7;
    ecx(bit);
    bl(sector_visible_bits[from_edx()]);
    edx(1);
    edx(from_edx() << bit);
    edx(from_edx() & from_ebx());
    if (!((long)from_edx() > 0))
        overlay_continuation_33752();
}
#pragma code_seg("_TEXT")

int overlay_billboard_zoom_visible(volatile OverlayProjectionFrame frame)
{
    return (long)frame.saved04 > 0x60;
}

int overlay_billboard_angle_and_listener(volatile OverlayProjectionFrame);
#pragma aux overlay_billboard_angle_and_listener modify exact [eax ecx esi];
int overlay_billboard_angle_and_listener(volatile OverlayProjectionFrame frame)
{
    const volatile unsigned char *sprite = (const volatile unsigned char *)from_ebp();
    ecx(*(const volatile short *)(sprite + 0x1c));
    esi(frame.item_index);
    ecx(from_ecx() - from_edx());
    eax(player_sprite[from_eax()]);
    ecx(from_ecx() & 0x7ff);
    return from_eax() == from_esi();
}

void overlay_center_listener_billboard(volatile OverlayProjectionFrame);
#pragma aux overlay_center_listener_billboard modify exact [eax ecx edi];
void overlay_center_listener_billboard(volatile OverlayProjectionFrame frame)
{
    edi(0);
    eax(from_eax() ^ from_esi());
    ecx(0);
    frame.first_x = from_edi();
    frame.first_y = from_eax();
}
