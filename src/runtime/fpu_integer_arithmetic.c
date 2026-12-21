#include "emuframe.h"

extern void extend_integer_from_c(RegisterWord value, RegisterWord destination);
#pragma aux extend_integer_from_c "extend_integer" parm [eax] [edx] \
    modify exact [eax edx];

extern void add_extended_from_c(RegisterWord left, RegisterWord right,
                                RegisterWord destination);
#pragma aux add_extended_from_c "add_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void multiply_extended_from_c(RegisterWord left, RegisterWord right,
                                     RegisterWord destination);
#pragma aux multiply_extended_from_c "multiply_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void subtract_extended_from_c(RegisterWord left, RegisterWord right,
                                     RegisterWord destination);
#pragma aux subtract_extended_from_c "subtract_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void divide_extended_from_c(RegisterWord left, RegisterWord right,
                                   RegisterWord destination);
#pragma aux divide_extended_from_c "divide_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

void fiadd_m32int(unsigned slot);
#pragma aux fiadd_m32int parm [edi] aborts modify exact [eax ebx ecx edx];
void fiadd_m32int(unsigned slot)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = x87_memory_low();
    scratch = X87_TEMP;
    extend_integer_from_c(bits, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = x87_destination();
    add_extended_from_c(left, right, destination);
    x87_continue();
}

void fimul_m32int(unsigned slot);
#pragma aux fimul_m32int parm [edi] aborts modify exact [eax ebx ecx edx];
void fimul_m32int(unsigned slot)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = x87_memory_low();
    scratch = X87_TEMP;
    extend_integer_from_c(bits, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = x87_destination();
    multiply_extended_from_c(left, right, destination);
    x87_continue();
}

void fisub_m32int(unsigned slot);
#pragma aux fisub_m32int parm [edi] aborts modify exact [eax ebx ecx edx];
void fisub_m32int(unsigned slot)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = x87_memory_low();
    scratch = X87_TEMP;
    extend_integer_from_c(bits, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = x87_destination();
    subtract_extended_from_c(left, right, destination);
    x87_continue();
}

void fisubr_m32int(unsigned slot);
#pragma aux fisubr_m32int parm [edi] aborts modify exact [eax ebx ecx edx];
void fisubr_m32int(unsigned slot)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = x87_memory_low();
    scratch = X87_TEMP;
    extend_integer_from_c(bits, scratch);
    left = x87_left(X87_TEMP);
    right = x87_right(slot);
    destination = x87_destination();
    subtract_extended_from_c(left, right, destination);
    x87_continue();
}

void fidiv_m32int(unsigned slot);
#pragma aux fidiv_m32int parm [edi] aborts modify exact [eax ebx ecx edx];
void fidiv_m32int(unsigned slot)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = x87_memory_low();
    scratch = X87_TEMP;
    extend_integer_from_c(bits, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = x87_destination();
    divide_extended_from_c(left, right, destination);
    x87_continue();
}

void fidivr_m32int(unsigned slot);
#pragma aux fidivr_m32int parm [edi] aborts modify exact [eax ebx ecx edx];
void fidivr_m32int(unsigned slot)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = x87_memory_low();
    scratch = X87_TEMP;
    extend_integer_from_c(bits, scratch);
    left = x87_left(X87_TEMP);
    right = x87_right(slot);
    destination = x87_destination();
    divide_extended_from_c(left, right, destination);
    x87_continue();
}
