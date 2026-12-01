typedef unsigned long Dword;
typedef long Coordinate;

typedef struct {
    Dword scratch04[9];
    Dword item_index;
    Dword scratch2c[11];
    Dword wall_end;
    Dword scratch5c[6];
    Dword sector_index, sprite_x, sprite_y;
    Dword scratch80[6], interpolation, scratch9c[2];
    Dword sprite_type, scratcha8;
    unsigned char color;
} OverlaySpriteFrame;

extern Dword from_eax(void), from_ecx(void), from_edx(void), from_esi(void);
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_ecx = "" value [ecx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
extern void eax(Dword), ebx(Dword), ecx(Dword), edx(Dword), esi(Dword);
#pragma aux eax = parm [eax] modify exact [];
#pragma aux ebx = parm [ebx] modify exact [];
#pragma aux ecx = parm [ecx] modify exact [];
#pragma aux edx = parm [edx] modify exact [];
#pragma aux esi = parm [esi] modify exact [];

/* The by-value argument models the sprite fields already in the map caller frame. */
extern const volatile Coordinate overlay_interpolation;
extern const volatile Dword sprite_previous_x[], sprite_previous_y[];

int overlay_sprite_type_is_three(void) { return from_ecx() == 3; }
int overlay_sprite_type_is_seven(void) { return from_ecx() == 7; }
int overlay_sprite_type_is_fifteen(void) { return from_ecx() == 15; }
int overlay_sprite_type_is_zero(void) { return from_ecx() == 0; }
int overlay_sprite_type_is_one(void) { return from_ecx() == 1; }

void overlay_store_interpolation(volatile OverlaySpriteFrame frame)
{
    eax(overlay_interpolation);
    frame.interpolation = from_eax();
}

/* Preserve the phase mask and signed interpolation scaling for each type. */
void overlay_sprite_phase_two(void);
#pragma aux overlay_sprite_phase_two modify exact [eax edx];
void overlay_sprite_phase_two(void)
{
    eax(from_eax() & from_ecx());
    edx(overlay_interpolation);
    eax(from_eax() << 15);
    edx((Coordinate)from_edx() >> 1);
}

void overlay_sprite_phase_four(void);
#pragma aux overlay_sprite_phase_four modify exact [eax edx];
void overlay_sprite_phase_four(void)
{
    eax(from_eax() & 3);
    edx(overlay_interpolation);
    eax(from_eax() << 14);
    edx((Coordinate)from_edx() >> 2);
}

void overlay_sprite_phase_eight(void);
#pragma aux overlay_sprite_phase_eight modify exact [eax edx];
void overlay_sprite_phase_eight(void)
{
    eax(from_eax() & 7);
    edx(overlay_interpolation);
    eax(from_eax() << 13);
    edx((Coordinate)from_edx() >> 3);
}

void overlay_sprite_phase_sixteen(void);
#pragma aux overlay_sprite_phase_sixteen modify exact [eax edx];
void overlay_sprite_phase_sixteen(void)
{
    eax(from_eax() & from_ecx());
    edx(overlay_interpolation);
    eax(from_eax() << 12);
    edx((Coordinate)from_edx() >> 4);
}

void overlay_mix_interpolation(volatile OverlaySpriteFrame);
#pragma aux overlay_mix_interpolation modify exact [edx];
void overlay_mix_interpolation(volatile OverlaySpriteFrame frame)
{
    edx(from_edx() + from_eax());
    frame.interpolation = from_edx();
}

void overlay_sprite_delta_x(volatile OverlaySpriteFrame);
#pragma aux overlay_sprite_delta_x modify exact [eax ebx ecx];
void overlay_sprite_delta_x(volatile OverlaySpriteFrame frame)
{
    eax(frame.item_index);
    ecx(from_eax());
    ecx(from_ecx() << 2);
    ecx(from_ecx() - from_eax());
    eax(frame.sprite_x);
    eax(from_eax() - sprite_previous_x[from_ecx()]);
    ebx(frame.interpolation);
}

void overlay_store_sprite_x_and_delta_y(volatile OverlaySpriteFrame);
#pragma aux overlay_store_sprite_x_and_delta_y modify exact [eax edx esi];
void overlay_store_sprite_x_and_delta_y(volatile OverlaySpriteFrame frame)
{
    edx(sprite_previous_x[from_ecx()]);
    esi(sprite_previous_y[from_ecx()]);
    edx(from_edx() + from_eax());
    eax(frame.sprite_y);
    eax(from_eax() - from_esi());
    frame.sprite_x = from_edx();
}

void overlay_store_interpolated_sprite_y(volatile OverlaySpriteFrame);
#pragma aux overlay_store_interpolated_sprite_y modify exact [edx];
void overlay_store_interpolated_sprite_y(volatile OverlaySpriteFrame frame)
{
    edx(sprite_previous_y[from_ecx()]);
    edx(from_edx() + from_eax());
    frame.sprite_y = from_edx();
}
