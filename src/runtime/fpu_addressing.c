typedef unsigned long Dword;

extern Dword ebx(Dword), esi(Dword), from_esi(void), from_ebp(void);
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux esi = "" parm [esi] value [esi] modify exact [];
#pragma aux from_esi = "" value [esi] modify exact [];
#pragma aux from_ebp = "" value [ebp] modify exact [];

#define DISP8_ADDRESS(offset) do { \
    long displacement = *(signed char *)from_esi(); \
    esi(from_esi() + 1); \
    return ebx((Dword)displacement + *(Dword *)(from_ebp() + (offset))); \
} while (0)
#define DISP32_ADDRESS(offset) do { \
    Dword displacement = *(Dword *)from_esi(); \
    esi(from_esi() + 4); \
    return ebx(displacement + *(Dword *)(from_ebp() + (offset))); \
} while (0)

Dword address_eax_disp8(void);
#pragma aux address_eax_disp8 value [ebx] modify exact [ebx esi];
Dword address_eax_disp8(void) { DISP8_ADDRESS(0x28); }
Dword address_ecx_disp8(void);
#pragma aux address_ecx_disp8 value [ebx] modify exact [ebx esi];
Dword address_ecx_disp8(void) { DISP8_ADDRESS(0x24); }
Dword address_edx_disp8(void);
#pragma aux address_edx_disp8 value [ebx] modify exact [ebx esi];
Dword address_edx_disp8(void) { DISP8_ADDRESS(0x20); }
Dword address_ebx_disp8(void);
#pragma aux address_ebx_disp8 value [ebx] modify exact [ebx esi];
Dword address_ebx_disp8(void) { DISP8_ADDRESS(0x1c); }
Dword address_esi_disp8(void);
#pragma aux address_esi_disp8 value [ebx] modify exact [ebx esi];
Dword address_esi_disp8(void) { DISP8_ADDRESS(0x10); }
Dword address_edi_disp8(void);
#pragma aux address_edi_disp8 value [ebx] modify exact [ebx esi];
Dword address_edi_disp8(void) { DISP8_ADDRESS(0x0c); }
Dword address_eax_disp32(void);
#pragma aux address_eax_disp32 value [ebx] modify exact [ebx esi];
Dword address_eax_disp32(void) { DISP32_ADDRESS(0x28); }
Dword address_ecx_disp32(void);
#pragma aux address_ecx_disp32 value [ebx] modify exact [ebx esi];
Dword address_ecx_disp32(void) { DISP32_ADDRESS(0x24); }
Dword address_edx_disp32(void);
#pragma aux address_edx_disp32 value [ebx] modify exact [ebx esi];
Dword address_edx_disp32(void) { DISP32_ADDRESS(0x20); }
Dword address_ebx_disp32(void);
#pragma aux address_ebx_disp32 value [ebx] modify exact [ebx esi];
Dword address_ebx_disp32(void) { DISP32_ADDRESS(0x1c); }
Dword address_esi_disp32(void);
#pragma aux address_esi_disp32 value [ebx] modify exact [ebx esi];
Dword address_esi_disp32(void) { DISP32_ADDRESS(0x10); }
Dword address_edi_disp32(void);
#pragma aux address_edi_disp32 value [ebx] modify exact [ebx esi];
Dword address_edi_disp32(void) { DISP32_ADDRESS(0x0c); }

Dword zero_ebx(void);
#pragma aux zero_ebx = 0x33 0xdb value [ebx] modify exact [ebx];
Dword address_eax(void);
#pragma aux address_eax value [ebx] modify exact [ebx];
Dword address_eax(void)
{
    return zero_ebx() + *(Dword *)(from_ebp() + 0x28);
}

Dword address_ecx(void);
#pragma aux address_ecx value [ebx] modify exact [ebx];
Dword address_ecx(void)
{
    return zero_ebx() + *(Dword *)(from_ebp() + 0x24);
}

Dword address_edx(void);
#pragma aux address_edx value [ebx] modify exact [ebx];
Dword address_edx(void)
{
    return zero_ebx() + *(Dword *)(from_ebp() + 0x20);
}

Dword address_ebx(void);
#pragma aux address_ebx value [ebx] modify exact [ebx];
Dword address_ebx(void)
{
    return zero_ebx() + *(Dword *)(from_ebp() + 0x1c);
}

Dword address_esi(void);
#pragma aux address_esi value [ebx] modify exact [ebx];
Dword address_esi(void)
{
    return zero_ebx() + *(Dword *)(from_ebp() + 0x10);
}

Dword address_edi(void);
#pragma aux address_edi value [ebx] modify exact [ebx];
Dword address_edi(void)
{
    return zero_ebx() + *(Dword *)(from_ebp() + 0xc);
}

void select_stack_segment(void);
#pragma aux select_stack_segment = 0x8b 0xca modify exact [ecx];
Dword address_esp(void);
#pragma aux address_esp value [ebx] modify exact [ebx ecx];
Dword address_esp(void)
{
    Dword value = zero_ebx() + *(Dword *)(from_ebp() + 0x18);
    select_stack_segment();
    return ebx(value);
}

Dword address_esp_disp8(void);
#pragma aux address_esp_disp8 value [ebx] modify exact [ebx esi ecx];
Dword address_esp_disp8(void)
{
    long displacement;
    Dword value;
    displacement = *(signed char *)from_esi();
    esi(from_esi() + 1);
    value = ebx((Dword)displacement + *(Dword *)(from_ebp() + 0x18));
    select_stack_segment();
    return value;
}

Dword address_ebp_disp8(void);
#pragma aux address_ebp_disp8 value [ebx] modify exact [ebx esi ecx];
Dword address_ebp_disp8(void)
{
    long displacement;
    Dword value;
    displacement = *(signed char *)from_esi();
    esi(from_esi() + 1);
    value = ebx((Dword)displacement + *(Dword *)(from_ebp() + 0x14));
    select_stack_segment();
    return value;
}
