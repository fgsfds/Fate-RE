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
extern const volatile Dword window_bottom, window_right, window_top, window_left;
extern const volatile Dword presentation_width, presentation_height, overlay_aspect_scale;
extern void push_icon_arg(Dword);
#pragma aux push_icon_arg = "" parm routine [] modify exact [];

extern void ax(unsigned short), al(unsigned char), ah(unsigned char);
extern unsigned char from_al(void);
extern short from_ax(void);
#pragma aux ax = parm [ax] modify exact [];
#pragma aux al = parm [al] modify exact [];
#pragma aux ah = parm [ah] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];

void overlay_icon_load_bottom_and_flags(void);
#pragma aux overlay_icon_load_bottom_and_flags modify exact [eax edx];
void overlay_icon_load_bottom_and_flags(void)
{
    const volatile unsigned char *sprite = (const volatile unsigned char *)from_ebp();
    edx(window_bottom);
    ax(*(const volatile unsigned short *)(sprite + 0xc));
}

void overlay_icon_push_bottom_and_load_right(void);
#pragma aux overlay_icon_push_bottom_and_load_right modify exact [eax ebx];
void overlay_icon_push_bottom_and_load_right(void)
{
    push_icon_arg(from_edx());
    ebx(window_right);
    ah(0);
}

void overlay_icon_push_right_and_load_top(void);
#pragma aux overlay_icon_push_right_and_load_top modify exact [eax esi];
void overlay_icon_push_right_and_load_top(void)
{
    push_icon_arg(from_ebx());
    esi(window_top);
    al(from_al() & 2);
}

void overlay_icon_push_top_and_load_left(void);
#pragma aux overlay_icon_push_top_and_load_left modify exact [eax edi];
void overlay_icon_push_top_and_load_left(void)
{
    push_icon_arg(from_esi());
    edi(window_left);
    eax((long)from_ax());
}

void overlay_icon_push_left_and_flip(void)
{
    push_icon_arg(from_edi());
    eax((long)from_eax() >> 1);
    push_icon_arg(from_eax());
}

void overlay_icon_push_tile_attributes(void)
{
    const volatile unsigned char *sprite = (const volatile unsigned char *)from_ebp();
    eax(0);
    al(sprite[0x11]);
    push_icon_arg(from_eax());
    eax(*(const volatile signed char *)(sprite + 0x10));
    push_icon_arg(from_eax());
    eax(*(const volatile short *)(sprite + 0xe));
    push_icon_arg(from_eax());
}

/* The icon has already pushed eight arguments at the selected placements. */
typedef struct {
    Dword tile, shade, palette, flip, left, top, right, bottom;
    OverlayProjectionFrame frame;
} OverlayIconCallFrame;

void overlay_icon_repeat_scale(volatile OverlayIconCallFrame);
#pragma aux overlay_icon_repeat_scale modify exact [eax ebx];
void overlay_icon_repeat_scale(volatile OverlayIconCallFrame call)
{
    const volatile unsigned char *sprite = (const volatile unsigned char *)from_ebp();
    eax(0);
    al(sprite[0x15]);
    eax(from_eax() * call.frame.saved04);
    ebx(overlay_aspect_scale);
}

void overlay_icon_screen_position(volatile OverlayIconCallFrame);
#pragma aux overlay_icon_screen_position modify exact [eax ebx edx esi];
void overlay_icon_screen_position(volatile OverlayIconCallFrame call)
{
    ebx(call.frame.first_y);
    edx(presentation_height);
    ebx(from_ebx() << 4);
    edx(from_edx() << 15);
    esi(call.frame.first_x);
    edx(from_edx() + from_ebx());
    ebx(presentation_width);
    esi(from_esi() << 4);
    ebx(from_ebx() << 15);
    esi(from_esi() + from_ebx());
    ebx(from_eax());
    eax(from_esi());
}

extern void rotatesprite(long, long, long, long, long, long, long, long, long, long, long, long);
#pragma aux rotatesprite parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

void overlay_draw_icon(volatile OverlayIconCallFrame call)
{
    rotatesprite(from_eax(), from_edx(), from_ebx(), from_ecx(), call.tile, call.shade,
                 call.palette, call.flip, call.left, call.top, call.right, call.bottom);
}
