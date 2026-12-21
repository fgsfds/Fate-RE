#include "emupush.h"

extern void extend_single_for_memory(RegisterWord value,
                                     RegisterWord destination);
#pragma aux extend_single_for_memory "extend_single" parm [eax] [edx] \
    modify exact [eax ebx ecx edx];

extern void add_extended_for_single(RegisterWord left, RegisterWord right,
                                    RegisterWord destination);
#pragma aux add_extended_for_single "add_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void multiply_extended_for_single(RegisterWord left, RegisterWord right,
                                         RegisterWord destination);
#pragma aux multiply_extended_for_single "multiply_extended" \
    parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx];

extern void subtract_extended_for_single(RegisterWord left, RegisterWord right,
                                         RegisterWord destination);
#pragma aux subtract_extended_for_single "subtract_extended" \
    parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx];

extern void divide_extended_for_single(RegisterWord left, RegisterWord right,
                                       RegisterWord destination);
#pragma aux divide_extended_for_single "divide_extended" \
    parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx];

void fadd_m32real(unsigned slot);
#pragma aux fadd_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fadd_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = X87_MEMORY_LOW;
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    add_extended_for_single(left, right, destination);
    x87_continue();
}

void fmul_m32real(unsigned slot);
#pragma aux fmul_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fmul_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = X87_MEMORY_LOW;
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    multiply_extended_for_single(left, right, destination);
    x87_continue();
}

void fsub_m32real(unsigned slot);
#pragma aux fsub_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fsub_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = X87_MEMORY_LOW;
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    subtract_extended_for_single(left, right, destination);
    x87_continue();
}

void fsubr_m32real(unsigned slot);
#pragma aux fsubr_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fsubr_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = X87_MEMORY_LOW;
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_TEMP);
    right = x87_right();
    destination = X87_SLOT(x87_top_slot(slot));
    subtract_extended_for_single(left, right, destination);
    x87_continue();
}

void fdiv_m32real(unsigned slot);
#pragma aux fdiv_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fdiv_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = X87_MEMORY_LOW;
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    divide_extended_for_single(left, right, destination);
    x87_continue();
}

void fdivr_m32real(unsigned slot);
#pragma aux fdivr_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fdivr_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = X87_MEMORY_LOW;
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_TEMP);
    right = x87_right();
    destination = X87_SLOT(x87_top_slot(slot));
    divide_extended_for_single(left, right, destination);
    x87_continue();
}

extern void extend_single_for_fld(RegisterWord value, RegisterWord destination);
#pragma aux extend_single_for_fld "extend_single" parm [eax] [edx] \
    modify exact [eax edx];

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts modify exact [];

void fld_m32real(RegisterWord top);
#pragma aux fld_m32real parm [edi] aborts \
    modify exact [eax ebx ecx edx edi];
void fld_m32real(RegisterWord top)
{
    RegisterWord operand, destination;

    X87_PUSH(top);
    operand = X87_MEMORY_LOW;
    destination = X87_SLOT(x87_top_slot(top));
    extend_single_for_fld(operand, destination);
    decode_next();
}
