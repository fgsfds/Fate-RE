typedef unsigned long Dword;

typedef struct {
    Dword saved04, camera_y, camera_x;
    Dword repeat_y, repeat_x, tile_height, tile_width, sprite_cosine, orientation_y, item_index, viewport_y, arrow_x_plus, viewport_x, scratch38[15], sector_index, sprite_x, sprite_y;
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
extern const volatile short listener_index, overlay_sprite_sine[], overlay_tile_width[], overlay_tile_height[];
extern const volatile unsigned char player_mode[];
extern const volatile Dword sprite_tile_animation[];
extern void al(unsigned char), dx(unsigned short), dh(unsigned char), dl(unsigned char);
extern signed char from_signed_al(void), from_signed_dl(void);
extern unsigned char from_dl(void);
extern short from_dx(void);
#pragma aux al = parm [al] modify exact [];
#pragma aux dx = parm [dx] modify exact [];
#pragma aux dh = parm [dh] modify exact [];
#pragma aux dl = parm [dl] modify exact [];
#pragma aux from_signed_al = "" value [al] modify exact [];
#pragma aux from_signed_dl = "" value [dl] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];

extern void overlay_continuation_33752(void);
#pragma aux overlay_continuation_33752 parm [] aborts modify exact [];

#pragma code_seg("CG332d5")
void overlay_floor_sprite_visible(void)
{
    eax(listener_index);
    al(player_mode[from_eax()]);
    eax(from_eax() & 0xff);
    if (!(from_eax() == 1))
        overlay_continuation_33752();
}
#pragma code_seg("_TEXT")

void overlay_floor_sprite_offsets(void);
#pragma aux overlay_floor_sprite_offsets modify exact [eax ebx edx esi];
void overlay_floor_sprite_offsets(void)
{
    const volatile unsigned char *sprite = (const volatile unsigned char *)from_ebp();
    ebx(*(const volatile short *)(sprite + 0xe));
    eax(sprite_tile_animation[from_ebx()]);
    eax((long)from_eax() >> 8);
    eax(from_eax() & 0xff);
    edx(from_signed_al());
    eax(*(const volatile signed char *)(sprite + 0x16));
    eax(from_eax() + from_edx());
    edx(sprite_tile_animation[from_ebx()]);
    edx((long)from_edx() >> 16);
    edx(from_edx() & 0xff);
    esi(*(const volatile signed char *)(sprite + 0x17));
    edx(from_signed_dl());
    esi(from_esi() + from_edx());
}

int overlay_floor_sprite_flipped_y(void);
#pragma aux overlay_floor_sprite_flipped_y modify exact [eax edx];
int overlay_floor_sprite_flipped_y(void)
{
    const volatile unsigned char *sprite = (const volatile unsigned char *)from_ebp();
    dx(*(const volatile unsigned short *)(sprite + 0xc));
    dh(0);
    dl(from_dl() & 8);
    edx(from_dx());
    return (long)from_edx() > 0;
}

void overlay_floor_sprite_negate_y(void);
#pragma aux overlay_floor_sprite_negate_y modify exact [esi];
void overlay_floor_sprite_negate_y(void)
{
    esi(0UL - from_esi());
}

void overlay_floor_sprite_load_dimensions(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_load_dimensions modify exact [edx];
void overlay_floor_sprite_load_dimensions(volatile OverlayProjectionFrame frame)
{
    const volatile unsigned char *sprite = (const volatile unsigned char *)from_ebp();
    edx(*(const volatile short *)(sprite + 0x1c));
    frame.sprite_angle = from_edx();
    edx(from_edx() + 0x200);
    edx(from_edx() & 0x7ff);
    edx(overlay_sprite_sine[from_edx()]);
    frame.sprite_cosine = from_edx();
    edx(overlay_tile_width[from_ebx()]);
    frame.tile_width = from_edx();
    edx(0);
    dl(sprite[0x14]);
    frame.repeat_x = from_edx();
    edx(overlay_tile_height[from_ebx()]);
    frame.tile_height = from_edx();
    edx(0);
    dl(sprite[0x15]);
    frame.repeat_y = from_edx();
    edx(frame.tile_width);
    edx((long)from_edx() >> 1);
}

void overlay_floor_sprite_scale_y(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_scale_y modify exact [eax ebx ecx edx esi edi];
void overlay_floor_sprite_scale_y(volatile OverlayProjectionFrame frame)
{
    eax(frame.tile_height);
    eax((long)from_eax() >> 1);
    edx(frame.repeat_y);
    eax(from_eax() + from_esi());
    edx(from_edx() * from_eax());
    ecx(frame.sprite_angle);
    ecx(overlay_sprite_sine[from_ecx()]);
    ebx(from_ebp());
    esi(frame.sprite_cosine);
    edi(from_edx());
    eax(from_ecx());
    frame.orientation_y = from_edx();
}

void overlay_floor_sprite_store_first_x(volatile OverlayProjectionFrame);
#pragma aux overlay_floor_sprite_store_first_x modify exact [eax ebx edx esi edi];
void overlay_floor_sprite_store_first_x(volatile OverlayProjectionFrame frame)
{
    edx(frame.sprite_x);
    esi(frame.sprite_cosine);
    ebx(frame.orientation_y);
    edi(from_ebp());
    esi(0UL - from_esi());
    edx(from_edx() + from_eax());
    eax(from_ecx());
    frame.first_x = from_edx();
}
