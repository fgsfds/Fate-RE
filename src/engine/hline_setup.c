typedef unsigned long Dword;

extern volatile unsigned char hmach4a[], hmach4b[], hmach4c[], hmach4d[];
extern volatile unsigned char hmach1a[], hmach1b[], hmach1c[], hmach1d[];

extern Dword rotate_hline_setup_bits(Dword value);
#pragma aux rotate_hline_setup_bits = "rol eax,6" \
    parm [eax] value [eax] modify exact [eax];
extern Dword merge_hline_setup_low_byte(void);
#pragma aux merge_hline_setup_low_byte = "db 8ah,0d8h" \
    value [ebx] modify exact [ebx];
extern Dword value_in_eax(Dword value);
#pragma aux value_in_eax = "" parm [eax] value [eax] modify exact [];

void setuphlineasm4(Dword x_bits, Dword base);
#pragma aux setuphlineasm4 parm [eax] [ebx] modify exact [eax ebx];
void setuphlineasm4(Dword x_bits, Dword base)
{
    Dword rotated = rotate_hline_setup_bits(x_bits);
    *(volatile Dword *)(hmach4a + 2) = value_in_eax(rotated);
    *(volatile Dword *)(hmach4b + 2) = value_in_eax(rotated);
    base = merge_hline_setup_low_byte();
    *(volatile Dword *)(hmach4c + 2) = value_in_eax(rotated);
    *(volatile Dword *)(hmach4d + 2) = value_in_eax(rotated);
    *(volatile Dword *)(hmach1a + 2) = base;
    *(volatile Dword *)(hmach1b + 2) = base;
    *(volatile Dword *)(hmach1c + 2) = base;
    *(volatile Dword *)(hmach1d + 2) = base;
}
