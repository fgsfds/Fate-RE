#include "emuframe.h"

extern void extend_double_from_c(RegisterWord low, RegisterWord high,
                                 RegisterWord destination);
#pragma aux extend_double_from_c "extend_double" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void add_extended_from_c(RegisterWord left, RegisterWord right,
                                RegisterWord destination);
#pragma aux add_extended_from_c "add_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void multiply_extended_from_c(RegisterWord left, RegisterWord right,
                                     RegisterWord destination);
#pragma aux multiply_extended_from_c "multiply_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

void fadd_m64real(unsigned slot);
#pragma aux fadd_m64real parm [edi] aborts modify exact [eax ebx ecx edx];
void fadd_m64real(unsigned slot)
{
    RegisterWord low, high, scratch, left, right, destination;
    low = x87_memory_low();
    high = x87_memory_high();
    scratch = X87_TEMP;
    extend_double_from_c(low, high, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = x87_destination();
    add_extended_from_c(left, right, destination);
    x87_continue();
}

void fmul_m64real(unsigned slot);
#pragma aux fmul_m64real parm [edi] aborts modify exact [eax ebx ecx edx];
void fmul_m64real(unsigned slot)
{
    RegisterWord low, high, scratch, left, right, destination;
    low = x87_memory_low();
    high = x87_memory_high();
    scratch = X87_TEMP;
    extend_double_from_c(low, high, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = x87_destination();
    multiply_extended_from_c(left, right, destination);
    x87_continue();
}

extern const unsigned short x87_previous_top[], x87_top_bits[], x87_tag_clear[];

RegisterWord previous_double_top(RegisterWord top);
#pragma aux previous_double_top = \
    "movzx edi,word ptr cs:[edi+x87_previous_top]" \
    parm [edi] value [edi] modify exact [edi];

void update_double_top_status(RegisterWord top);
#pragma aux update_double_top_status = "db 2eh" \
    "mov bx,word ptr [edi+x87_top_bits]" "db 3eh" \
    "and word ptr [ebp+4],0c7ffh" "db 3eh" \
    "or word ptr [ebp+4],bx" parm [edi] modify exact [ebx];

void clear_previous_double_tag(RegisterWord top);
#pragma aux clear_previous_double_tag = "db 2eh" \
    "mov bx,word ptr [edi+x87_tag_clear]" "db 3eh" \
    "and word ptr [ebp+8],bx" parm [edi] modify exact [ebx];

extern void dispatch_next_fpu_instruction(void);
#pragma aux dispatch_next_fpu_instruction "decode_next" aborts modify exact [];

void fld_m64real(RegisterWord top);
#pragma aux fld_m64real parm [edi] aborts \
    modify exact [eax ebx ecx edx edi];
void fld_m64real(RegisterWord top)
{
    RegisterWord low, high, destination;

    top = previous_double_top(top);
    update_double_top_status(top);
    clear_previous_double_tag(top);
    low = x87_memory_low();
    high = x87_memory_high();
    destination = x87_destination();
    extend_double_from_c(low, high, destination);
    dispatch_next_fpu_instruction();
}
