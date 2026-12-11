typedef unsigned long Dword;

extern Dword eax(Dword), edx(Dword), from_eax(void), from_edx(void);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux from_eax = "" value [eax] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];

extern volatile Dword held_previous_x, held_previous_z;
extern const volatile unsigned char proximity_sprite_x[];
extern const volatile unsigned char proximity_sprite_y[];
extern const volatile unsigned char proximity_sprite_z[];

void held_sprite_snapshot(void);
#pragma aux held_sprite_snapshot aborts modify exact [eax edx];
void held_sprite_snapshot(void)
{
    edx(*(const volatile Dword *)(proximity_sprite_x + from_eax()));
    held_previous_x = from_edx();
    edx(*(const volatile Dword *)(proximity_sprite_y + from_eax()));
    eax(*(const volatile Dword *)(proximity_sprite_z + from_eax()));
    held_previous_z = from_eax();
}
