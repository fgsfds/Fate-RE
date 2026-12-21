#include "emuframe.h"

extern void extend_single_from_c(RegisterWord bits, RegisterWord destination);
#pragma aux extend_single_from_c "extend_single" parm [eax] [edx] modify exact [eax edx];

extern RegisterWord compare_extended_from_c(RegisterWord left, RegisterWord right);
#pragma aux compare_extended_from_c "compare_extended" parm [eax] [edx] value [eax] \
    modify exact [eax edx];

extern void update_flags_from_c(RegisterWord condition);
#pragma aux update_flags_from_c "update_flags" parm [eax] aborts modify exact [];

extern void update_flags_pop_from_c(RegisterWord condition);
#pragma aux update_flags_pop_from_c "update_flags_pop" parm [eax] aborts modify exact [];

void fcom_m32real(unsigned slot);
#pragma aux fcom_m32real parm [edi] aborts modify exact [eax edx];
void fcom_m32real(unsigned slot)
{
    RegisterWord bits, scratch, top, condition;
    bits = x87_memory_low();
    scratch = X87_TEMP;
    extend_single_from_c(bits, scratch);
    top = x87_left(X87_SLOT(slot));
    scratch = X87_TEMP;
    condition = compare_extended_from_c(top, scratch);
    update_flags_from_c(condition);
}

void fcomp_m32real(unsigned slot);
#pragma aux fcomp_m32real parm [edi] aborts modify exact [eax edx];
void fcomp_m32real(unsigned slot)
{
    RegisterWord bits, scratch, top, condition;
    bits = x87_memory_low();
    scratch = X87_TEMP;
    extend_single_from_c(bits, scratch);
    top = x87_left(X87_SLOT(slot));
    scratch = X87_TEMP;
    condition = compare_extended_from_c(top, scratch);
    update_flags_pop_from_c(condition);
}
