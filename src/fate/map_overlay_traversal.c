typedef unsigned long Dword;

typedef struct {
    Dword saved04, camera_y, camera_x;
    Dword scratch10[6], item_index, viewport_y, arrow_x_plus, viewport_x, scratch38[15], sector_index, sprite_x, sprite_y;
    Dword y_basis0, y_basis1, x_basis0, x_basis1;
    Dword second_y, second_x, scratch98, first_x, first_y, sprite_angle, delta_y;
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
extern const volatile short overlay_next_sprite[], numsectors;
extern const volatile short overlay_tile_width[], overlay_tile_height[];
extern const volatile unsigned char shown_walls[];
extern void dl(unsigned char);
#pragma aux dl = parm [dl] modify exact [];

extern void overlay_continuation_32b85(void);
#pragma aux overlay_continuation_32b85 parm [] aborts modify exact [];
extern void overlay_continuation_3397e(void);
#pragma aux overlay_continuation_3397e parm [] aborts modify exact [];

void overlay_advance_sprite_chain(volatile OverlayProjectionFrame frame)
{
    eax(frame.item_index);
    eax(overlay_next_sprite[from_eax()]);
    frame.item_index = from_eax();
}

#pragma code_seg("CG3377f")
void overlay_sprite_sector_remaining(volatile OverlayProjectionFrame frame);
#pragma aux overlay_sprite_sector_remaining modify exact [eax esi];
void overlay_sprite_sector_remaining(volatile OverlayProjectionFrame frame)
{
    esi(frame.sector_index);
    eax(numsectors);
    if ((long)from_eax() > (long)from_esi())
        overlay_continuation_32b85();
}
#pragma code_seg("_TEXT")

void overlay_begin_outer_wall_pass(volatile OverlayProjectionFrame);
#pragma aux overlay_begin_outer_wall_pass modify exact [edi];
void overlay_begin_outer_wall_pass(volatile OverlayProjectionFrame frame)
{
    edi(0);
    frame.sector_index = from_edi();
}

#pragma code_seg("CG337d2")
void overlay_is_outer_wall(void)
{
    const volatile unsigned char *wall = (const volatile unsigned char *)from_ebp();
    if (!(*(const volatile short *)(wall + 0xa) < 0))
        overlay_continuation_3397e();
}
#pragma code_seg("_TEXT")

#pragma code_seg("CG337f3")
void overlay_outer_wall_visible(volatile OverlayProjectionFrame frame);
#pragma aux overlay_outer_wall_visible modify exact [eax ecx edx];
void overlay_outer_wall_visible(volatile OverlayProjectionFrame frame)
{
    Dword bit = frame.item_index;
    ecx(bit);
    eax((long)from_eax() >> 3);
    edx(0);
    bit &= 7;
    ecx(bit);
    dl(shown_walls[from_eax()]);
    eax(1);
    eax(from_eax() << bit);
    if (!((from_edx() & from_eax()) != 0))
        overlay_continuation_3397e();
}
#pragma code_seg("_TEXT")

#pragma code_seg("CG33807")
void overlay_outer_tile_has_width(void)
{
    const volatile unsigned char *wall = (const volatile unsigned char *)from_ebp();
    eax(*(const volatile short *)(wall + 0x10));
    eax(from_eax() + from_eax());
    if (!(*(const volatile short *)((const volatile unsigned char *)overlay_tile_width + from_eax()) != 0))
        overlay_continuation_3397e();
}
#pragma code_seg("_TEXT")

#pragma code_seg("CG33815")
void overlay_outer_tile_has_height(void)
{
    if (!(*(const volatile short *)((const volatile unsigned char *)overlay_tile_height + from_eax()) != 0))
        overlay_continuation_3397e();
}
#pragma code_seg("_TEXT")

int overlay_outer_point_cached(volatile OverlayProjectionFrame frame)
{
    eax(frame.item_index);
    return from_eax() == frame.sprite_angle;
}

void overlay_use_cached_outer_point(volatile OverlayProjectionFrame frame)
{
    eax(frame.second_x);
    frame.first_x = from_eax();
    eax(frame.second_y);
}
