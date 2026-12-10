typedef unsigned long Dword;

extern Dword ebx(Dword), esi(Dword), from_esi(void), from_ebp(void);
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];

void select_stack_segment(void);
#pragma aux select_stack_segment = 0x8b 0xca modify exact [ecx];

Dword address_esp_disp32(void);
#pragma aux address_esp_disp32 value [ebx] modify exact [ebx esi ecx];
Dword address_esp_disp32(void)
{
    Dword displacement;
    Dword value;

    displacement = *(Dword *)from_esi();
    esi(from_esi() + 4);
    value = ebx(displacement + *(Dword *)(from_ebp() + 0x18));
    select_stack_segment();
    return value;
}
