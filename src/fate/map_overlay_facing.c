typedef unsigned long Dword;
typedef long Coordinate;

typedef struct {
    Dword saved04, camera_y, camera_x;
    Dword scratch10[6], item_index, scratch2c[19], sprite_x, sprite_y;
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
extern const volatile short listener_index, overlay_sine_table[], player_sprite[];
extern const volatile unsigned char player_mode[];
extern const volatile Dword overlay_aspect_scale;
extern void dl(unsigned char);
extern unsigned short from_ax(void);
#pragma aux dl = parm [dl] modify exact [];
#pragma aux from_ax = "" value [ax] modify exact [];

extern void overlay_continuation_33752(void);
#pragma aux overlay_continuation_33752 parm [] aborts modify exact [];
extern void overlay_continuation_32f92(void);
#pragma aux overlay_continuation_32f92 parm [] aborts modify exact [];

#pragma code_seg("CG32d2b")
void overlay_face_sprite_is_axis_aligned(void)
{ if (!(from_ax() == 0))
        overlay_continuation_33752();
}
#pragma code_seg("_TEXT")

void overlay_translate_facing_sprite(volatile OverlayProjectionFrame);
#pragma aux overlay_translate_facing_sprite modify exact [eax ebx ecx edx esi edi];
void overlay_translate_facing_sprite(volatile OverlayProjectionFrame frame)
{
    ecx(frame.sprite_x);
    eax(frame.camera_x);
    edx(frame.camera_y);
    ecx(from_ecx() - from_eax());
    eax(frame.sprite_y);
    edi(frame.x_basis0);
    eax(from_eax() - from_edx());
    ebx(frame.x_basis1);
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0UL - from_esi());
    eax(from_ecx());
}

void overlay_store_facing_x(volatile OverlayProjectionFrame);
#pragma aux overlay_store_facing_x modify exact [eax ebx esi edi];
void overlay_store_facing_x(volatile OverlayProjectionFrame frame)
{
    edi(frame.y_basis0);
    ebx(frame.y_basis1);
    frame.first_x = from_eax();
    esi(from_ecx());
    eax(frame.delta_y);
}

#pragma code_seg("CG32db5")
void overlay_is_first_person_arrow(volatile OverlayProjectionFrame frame);
#pragma aux overlay_is_first_person_arrow modify exact [eax edx];
void overlay_is_first_person_arrow(volatile OverlayProjectionFrame frame)
{
    frame.first_y = from_eax();
    eax(listener_index);
    edx(0);
    dl(player_mode[from_eax()]);
    if (!(from_edx() == 1))
        overlay_continuation_32f92();
}
#pragma code_seg("_TEXT")

void overlay_load_sprite_cosine(void);
#pragma aux overlay_load_sprite_cosine modify exact [eax ecx];
void overlay_load_sprite_cosine(void)
{
    const volatile unsigned char *sprite = (const volatile unsigned char *)from_ebp();
    eax(*(const volatile short *)(sprite + 0x1c));
    eax(from_eax() + 0x200);
    eax(from_eax() & 0x7ff);
    ecx(overlay_sine_table[from_eax()]);
}

void overlay_project_sprite_direction(volatile OverlayProjectionFrame);
#pragma aux overlay_project_sprite_direction modify exact [eax ebx ecx esi edi];
void overlay_project_sprite_direction(volatile OverlayProjectionFrame frame)
{
    edi(frame.x_basis0);
    eax(overlay_sine_table[from_eax()]);
    ebx(frame.x_basis1);
    eax((Coordinate)from_eax() >> 7);
    ecx((Coordinate)from_ecx() >> 7);
    esi(from_eax());
    frame.delta_y = from_eax();
    esi(0UL - from_esi());
    eax(from_ecx());
}

void overlay_store_arrow_x(volatile OverlayProjectionFrame);
#pragma aux overlay_store_arrow_x modify exact [eax ebx esi];
void overlay_store_arrow_x(volatile OverlayProjectionFrame frame)
{
    ebx(frame.x_basis1);
    frame.second_x = from_eax();
    esi(from_ecx());
    eax(frame.delta_y);
}

int overlay_store_arrow_y_and_test_listener(volatile OverlayProjectionFrame);
#pragma aux overlay_store_arrow_y_and_test_listener modify exact [eax edx];
int overlay_store_arrow_y_and_test_listener(volatile OverlayProjectionFrame frame)
{
    frame.second_y = from_eax();
    eax(listener_index);
    edx(frame.item_index);
    eax(player_sprite[from_eax()]);
    return from_eax() == from_edx();
}

void overlay_set_listener_arrow(volatile OverlayProjectionFrame);
#pragma aux overlay_set_listener_arrow modify exact [eax ebx ecx];
void overlay_set_listener_arrow(volatile OverlayProjectionFrame frame)
{
    eax(frame.saved04);
    eax(from_eax() << 5);
    ebx(0);
    ecx(from_eax());
    frame.second_y = from_eax();
    ecx(0UL - from_ecx());
    frame.second_x = from_ebx();
    frame.second_y = from_ecx();
}

void overlay_load_arrow_scale(volatile OverlayProjectionFrame);
#pragma aux overlay_load_arrow_scale modify exact [eax ebx];
void overlay_load_arrow_scale(volatile OverlayProjectionFrame frame)
{
    eax(frame.second_x);
    ebx(overlay_aspect_scale);
}
