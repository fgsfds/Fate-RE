#include "emuframe.h"

extern void extend_double_from_c(RegisterWord low, RegisterWord high,
                                 RegisterWord destination);
#pragma aux extend_double_from_c "extend_double" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern RegisterWord compare_extended_from_c(RegisterWord left, RegisterWord right);
#pragma aux compare_extended_from_c "compare_extended" parm [eax] [edx] value [eax] \
    modify exact [eax edx];

extern void update_flags_from_c(RegisterWord condition);
#pragma aux update_flags_from_c "update_flags" parm [eax] aborts modify exact [];

extern void update_flags_pop_from_c(RegisterWord condition);
#pragma aux update_flags_pop_from_c "update_flags_pop" parm [eax] aborts modify exact [];

void fcom_m64real(unsigned slot);
#pragma aux fcom_m64real parm [edi] aborts modify exact [eax ebx ecx edx];
void fcom_m64real(unsigned slot)
{
    RegisterWord low, high, scratch, top, condition;
    low = x87_memory_low();
    high = x87_memory_high();
    scratch = X87_TEMP;
    extend_double_from_c(low, high, scratch);
    top = x87_left(X87_SLOT(slot));
    scratch = X87_TEMP;
    condition = compare_extended_from_c(top, scratch);
    update_flags_from_c(condition);
}

void fcomp_m64real(unsigned slot);
#pragma aux fcomp_m64real parm [edi] aborts modify exact [eax ebx ecx edx];
void fcomp_m64real(unsigned slot)
{
    RegisterWord low, high, scratch, top, condition;
    low = x87_memory_low();
    high = x87_memory_high();
    scratch = X87_TEMP;
    extend_double_from_c(low, high, scratch);
    top = x87_left(X87_SLOT(slot));
    scratch = X87_TEMP;
    condition = compare_extended_from_c(top, scratch);
    update_flags_pop_from_c(condition);
}
