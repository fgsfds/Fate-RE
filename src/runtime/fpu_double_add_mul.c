#include "emupush.h"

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
    low = X87_MEMORY_LOW;
    high = X87_MEMORY_HIGH;
    scratch = X87_TEMP;
    extend_double_from_c(low, high, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    add_extended_from_c(left, right, destination);
    x87_continue();
}

void fmul_m64real(unsigned slot);
#pragma aux fmul_m64real parm [edi] aborts modify exact [eax ebx ecx edx];
void fmul_m64real(unsigned slot)
{
    RegisterWord low, high, scratch, left, right, destination;
    low = X87_MEMORY_LOW;
    high = X87_MEMORY_HIGH;
    scratch = X87_TEMP;
    extend_double_from_c(low, high, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    multiply_extended_from_c(left, right, destination);
    x87_continue();
}

extern void dispatch_next_fpu_instruction(void);
#pragma aux dispatch_next_fpu_instruction "decode_next" aborts modify exact [];

void fld_m64real(RegisterWord top);
#pragma aux fld_m64real parm [edi] aborts \
    modify exact [eax ebx ecx edx edi];
void fld_m64real(RegisterWord top)
{
    RegisterWord low, high, destination;

    X87_PUSH(top);
    low = X87_MEMORY_LOW;
    high = X87_MEMORY_HIGH;
    destination = X87_SLOT(x87_top_slot(top));
    extend_double_from_c(low, high, destination);
    dispatch_next_fpu_instruction();
}
