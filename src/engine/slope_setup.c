typedef unsigned long Dword;
extern unsigned char ah(unsigned char), from_al(void), from_ah(void);
extern Dword edx(Dword), from_edx(void);
extern void shift_x_mask(void), shift_y_mask(void), subtract_al_from_ah(void);
/* Preserve the original noncanonical byte-register instruction encodings. */
#pragma aux ah = "" parm [ah] value [ah] modify exact [];
#pragma aux from_al = "" value [al] modify exact [];
#pragma aux from_ah = "" value [ah] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux from_edx = "" value [edx] modify exact [];
#pragma aux shift_x_mask = "db 8ah, 0c8h" "shl edx, cl" modify exact [ecx edx];
#pragma aux shift_y_mask = "db 8ah, 0cch" "shl edx, cl" modify exact [ecx edx];
#pragma aux shift_x_mask_with_y_bits = "db 8ah, 0c8h" "db 02h, 0cch" "shl edx, cl" modify exact [ecx edx];
#pragma aux rotate_y_mask = "db 8ah, 0cch" "ror edx, cl" modify exact [ecx edx];
#pragma aux subtract_al_from_ah = "db 2ah, 0e0h" modify exact [eax];
extern volatile Dword code_operand_6503a, code_operand_65033, code_operand_64f8c;
extern volatile Dword code_operand_6502b;
extern volatile unsigned char code_operand_65028, code_operand_65023;
extern volatile long asm1;
extern volatile float asm2;
void setupslopevlin(Dword x_bits, Dword tile_address, Dword stride);
#pragma aux setupslopevlin parm [eax] [ebx] [ecx] modify exact [eax ebx ecx edx];
void setupslopevlin(Dword x_bits, Dword tile_address, Dword stride)
{
    code_operand_6503a = tile_address;
    code_operand_65033 = stride;
    stride = 0UL - stride;
    code_operand_64f8c = stride;
    edx(1);
    shift_x_mask();
    edx(from_edx() - 1);
    shift_y_mask();
    code_operand_6502b = from_edx();
    ah((unsigned char)(0U - from_ah()));
    code_operand_65028 = from_ah();
    subtract_al_from_ah();
    code_operand_65023 = from_ah();
    asm2 = (float)asm1;
}


extern void shift_x_mask_with_y_bits(void), rotate_y_mask(void);
extern volatile Dword code_operand_64edc, code_operand_64ef9;
extern volatile Dword code_operand_64ee4, code_operand_64f05;
extern volatile unsigned char code_operand_64ecd, code_operand_64ef0;
extern volatile Dword code_operand_64f10, code_operand_64ec7, code_operand_64eea;

void setupslopevlin2(Dword x_bits, Dword tile_address,
                     Dword second_tile_address, Dword stride);
#pragma aux setupslopevlin2 parm [eax] [edx] [esi] [edi] modify exact [ecx edx];
void setupslopevlin2(Dword x_bits, Dword tile_address,
                     Dword second_tile_address, Dword stride)
{
    code_operand_64edc = tile_address;
    code_operand_64ef9 = tile_address;
    code_operand_64ee4 = second_tile_address;
    code_operand_64f05 = second_tile_address;
    code_operand_64ecd = from_ah();
    code_operand_64ef0 = from_ah();
    code_operand_64f10 = stride;
    edx(1);
    shift_x_mask_with_y_bits();
    edx(from_edx() - 1);
    rotate_y_mask();
    code_operand_64ec7 = from_edx();
    code_operand_64eea = from_edx();
}
