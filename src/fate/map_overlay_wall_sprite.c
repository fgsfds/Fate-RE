typedef unsigned long Dword;

typedef struct {
    Dword saved04, camera_y, camera_x;
    Dword scratch10[5], orientation_y, item_index, viewport_y, arrow_x_plus, viewport_x, scratch38[15], sector_index, sprite_x, sprite_y;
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
extern const volatile Dword sprite_tile_animation[];
extern const volatile short overlay_sprite_sine[], overlay_tile_width[];
extern void dx(unsigned short), dh(unsigned char), dl(unsigned char);
extern signed char from_signed_al(void);
extern unsigned char from_dl(void);
extern short from_dx(void);
#pragma aux dx = parm [dx] modify exact [];
#pragma aux dh = parm [dh] modify exact [];
#pragma aux dl = parm [dl] modify exact [];
#pragma aux from_signed_al = "" value [al] modify exact [];
#pragma aux from_dl = "" value [dl] modify exact [];
#pragma aux from_dx = "" value [dx] modify exact [];

void overlay_wall_sprite_origin(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_origin modify exact [eax ebx edx];
void overlay_wall_sprite_origin(volatile OverlayProjectionFrame frame)
{
    const volatile unsigned char *sprite = (const volatile unsigned char *)from_ebp();
    eax(frame.sprite_x);
    frame.first_x = from_eax();
    eax(frame.sprite_y);
    ebx(*(const volatile short *)(sprite + 0xe));
    frame.first_y = from_eax();
    eax(sprite_tile_animation[from_ebx()]);
    eax((long)from_eax() >> 8);
    eax(from_eax() & 0xff);
    edx(from_signed_al());
    eax(*(const volatile signed char *)(sprite + 0x16));
    eax(from_eax() + from_edx());
}

int overlay_wall_sprite_flipped(void);
#pragma aux overlay_wall_sprite_flipped modify exact [eax edx];
int overlay_wall_sprite_flipped(void)
{
    const volatile unsigned char *sprite = (const volatile unsigned char *)from_ebp();
    dx(*(const volatile unsigned short *)(sprite + 0xc));
    dh(0);
    dl(from_dl() & 4);
    edx(from_dx());
    return (long)from_edx() > 0;
}

void overlay_negate_wall_sprite_offset(void)
{
    eax(0UL - from_eax());
}

void overlay_wall_sprite_sine_and_width(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_sine_and_width modify exact [ecx edx esi edi];
void overlay_wall_sprite_sine_and_width(volatile OverlayProjectionFrame frame)
{
    const volatile unsigned char *sprite = (const volatile unsigned char *)from_ebp();
    edx(*(const volatile short *)(sprite + 0x1c));
    frame.sprite_angle = from_edx();
    edx(0);
    dl(sprite[0x14]);
    frame.sprite_width = from_edx();
    edx(frame.sprite_angle);
    edx(from_edx() & 0x7ff);
    edi(frame.sprite_width);
    ecx(overlay_sprite_sine[from_edx()]);
    ecx(from_ecx() * from_edi());
    edx(frame.sprite_angle);
    edx(from_edx() + 0x600);
    edx(from_edx() & 0x7ff);
    esi(from_edi());
    edx(overlay_sprite_sine[from_edx()]);
    esi(from_esi() * from_edx());
    edx(overlay_tile_width[from_ebx()]);
}

void overlay_wall_sprite_offset_average(volatile OverlayProjectionFrame);
#pragma aux overlay_wall_sprite_offset_average modify exact [eax ebx edx edi];
void overlay_wall_sprite_offset_average(volatile OverlayProjectionFrame frame)
{
    frame.sprite_width = from_edx();
    edx((long)from_edx() >> 1);
    edi(frame.x_basis0);
    edx(from_edx() + from_eax());
    frame.orientation_y = from_esi();
    ebx(from_edx());
    eax(from_ecx());
    frame.sprite_angle = from_edx();
}
