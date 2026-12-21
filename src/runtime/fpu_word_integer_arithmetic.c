#include "emuframe.h"

extern void extend_word_integer_from_c(RegisterWord value, RegisterWord destination);
#pragma aux extend_word_integer_from_c "extend_integer" parm [eax] [edx] \
    modify exact [eax edx];

extern void add_word_extended_from_c(RegisterWord left, RegisterWord right,
                                     RegisterWord destination);
#pragma aux add_word_extended_from_c "add_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void multiply_word_extended_from_c(RegisterWord left, RegisterWord right,
                                          RegisterWord destination);
#pragma aux multiply_word_extended_from_c "multiply_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void subtract_word_extended_from_c(RegisterWord left, RegisterWord right,
                                          RegisterWord destination);
#pragma aux subtract_word_extended_from_c "subtract_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void divide_word_extended_from_c(RegisterWord left, RegisterWord right,
                                        RegisterWord destination);
#pragma aux divide_word_extended_from_c "divide_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

void fiadd_m16int(unsigned slot);
#pragma aux fiadd_m16int parm [edi] aborts modify exact [eax ebx ecx edx];
void fiadd_m16int(unsigned slot)
{
    RegisterWord value, scratch, left, right, destination;
    value = X87_MEMORY_WORD;
    scratch = X87_TEMP;
    extend_word_integer_from_c(value, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    add_word_extended_from_c(left, right, destination);
    x87_continue();
}

void fimul_m16int(unsigned slot);
#pragma aux fimul_m16int parm [edi] aborts modify exact [eax ebx ecx edx];
void fimul_m16int(unsigned slot)
{
    RegisterWord value, scratch, left, right, destination;
    value = X87_MEMORY_WORD;
    scratch = X87_TEMP;
    extend_word_integer_from_c(value, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    multiply_word_extended_from_c(left, right, destination);
    x87_continue();
}

void fisub_m16int(unsigned slot);
#pragma aux fisub_m16int parm [edi] aborts modify exact [eax ebx ecx edx];
void fisub_m16int(unsigned slot)
{
    RegisterWord value, scratch, left, right, destination;
    value = X87_MEMORY_WORD;
    scratch = X87_TEMP;
    extend_word_integer_from_c(value, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    subtract_word_extended_from_c(left, right, destination);
    x87_continue();
}

void fisubr_m16int(unsigned slot);
#pragma aux fisubr_m16int parm [edi] aborts modify exact [eax ebx ecx edx];
void fisubr_m16int(unsigned slot)
{
    RegisterWord value, scratch, left, right, destination;
    value = X87_MEMORY_WORD;
    scratch = X87_TEMP;
    extend_word_integer_from_c(value, scratch);
    left = x87_left(X87_TEMP);
    right = x87_right();
    destination = X87_SLOT(x87_top_slot(slot));
    subtract_word_extended_from_c(left, right, destination);
    x87_continue();
}

void fidiv_m16int(unsigned slot);
#pragma aux fidiv_m16int parm [edi] aborts modify exact [eax ebx ecx edx];
void fidiv_m16int(unsigned slot)
{
    RegisterWord value, scratch, left, right, destination;
    value = X87_MEMORY_WORD;
    scratch = X87_TEMP;
    extend_word_integer_from_c(value, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    divide_word_extended_from_c(left, right, destination);
    x87_continue();
}

void fidivr_m16int(unsigned slot);
#pragma aux fidivr_m16int parm [edi] aborts modify exact [eax ebx ecx edx];
void fidivr_m16int(unsigned slot)
{
    RegisterWord value, scratch, left, right, destination;
    value = X87_MEMORY_WORD;
    scratch = X87_TEMP;
    extend_word_integer_from_c(value, scratch);
    left = x87_left(X87_TEMP);
    right = x87_right();
    destination = X87_SLOT(x87_top_slot(slot));
    divide_word_extended_from_c(left, right, destination);
    x87_continue();
}
