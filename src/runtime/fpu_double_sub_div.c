#include "emuframe.h"

extern void extend_double_from_c(RegisterWord low, RegisterWord high,
                                 RegisterWord destination);
#pragma aux extend_double_from_c "extend_double" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void subtract_extended_from_c(RegisterWord left, RegisterWord right,
                                     RegisterWord destination);
#pragma aux subtract_extended_from_c "subtract_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void divide_extended_from_c(RegisterWord left, RegisterWord right,
                                   RegisterWord destination);
#pragma aux divide_extended_from_c "divide_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

void fsub_m64real(unsigned slot);
#pragma aux fsub_m64real parm [edi] aborts modify exact [eax ebx ecx edx];
void fsub_m64real(unsigned slot)
{
    RegisterWord low, high, scratch, left, right, destination;
    low = X87_MEMORY_LOW;
    high = X87_MEMORY_HIGH;
    scratch = X87_TEMP;
    extend_double_from_c(low, high, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    subtract_extended_from_c(left, right, destination);
    x87_continue();
}

void fsubr_m64real(unsigned slot);
#pragma aux fsubr_m64real parm [edi] aborts modify exact [eax ebx ecx edx];
void fsubr_m64real(unsigned slot)
{
    RegisterWord low, high, scratch, left, right, destination;
    low = X87_MEMORY_LOW;
    high = X87_MEMORY_HIGH;
    scratch = X87_TEMP;
    extend_double_from_c(low, high, scratch);
    left = x87_left(X87_TEMP);
    right = x87_right();
    destination = X87_SLOT(x87_top_slot(slot));
    subtract_extended_from_c(left, right, destination);
    x87_continue();
}

void fdiv_m64real(unsigned slot);
#pragma aux fdiv_m64real parm [edi] aborts modify exact [eax ebx ecx edx];
void fdiv_m64real(unsigned slot)
{
    RegisterWord low, high, scratch, left, right, destination;
    low = X87_MEMORY_LOW;
    high = X87_MEMORY_HIGH;
    scratch = X87_TEMP;
    extend_double_from_c(low, high, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = X87_SLOT(x87_top_slot(slot));
    divide_extended_from_c(left, right, destination);
    x87_continue();
}

void fdivr_m64real(unsigned slot);
#pragma aux fdivr_m64real parm [edi] aborts modify exact [eax ebx ecx edx];
void fdivr_m64real(unsigned slot)
{
    RegisterWord low, high, scratch, left, right, destination;
    low = X87_MEMORY_LOW;
    high = X87_MEMORY_HIGH;
    scratch = X87_TEMP;
    extend_double_from_c(low, high, scratch);
    left = x87_left(X87_TEMP);
    right = x87_right();
    destination = X87_SLOT(x87_top_slot(slot));
    divide_extended_from_c(left, right, destination);
    x87_continue();
}
