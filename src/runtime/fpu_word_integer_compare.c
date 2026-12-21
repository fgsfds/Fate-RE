#include "emuframe.h"

extern void extend_word_compare_integer(RegisterWord value, RegisterWord destination);
#pragma aux extend_word_compare_integer "extend_integer" parm [eax] [edx] \
    modify exact [eax edx];

extern RegisterWord compare_word_extended(RegisterWord left, RegisterWord right);
#pragma aux compare_word_extended "compare_extended" parm [eax] [edx] value [eax] \
    modify exact [eax edx];

extern void update_word_compare_flags(RegisterWord condition);
#pragma aux update_word_compare_flags "update_flags" parm [eax] aborts modify exact [];

extern void update_word_compare_flags_pop(RegisterWord condition);
#pragma aux update_word_compare_flags_pop "update_flags_pop" parm [eax] \
    aborts modify exact [];

void ficom_m16int(unsigned slot);
#pragma aux ficom_m16int parm [edi] aborts modify exact [eax edx];
void ficom_m16int(unsigned slot)
{
    RegisterWord bits, scratch, top, condition;
    bits = x87_memory_word();
    scratch = X87_TEMP;
    extend_word_compare_integer(bits, scratch);
    top = x87_left(X87_SLOT(slot));
    scratch = X87_TEMP;
    condition = compare_word_extended(top, scratch);
    update_word_compare_flags(condition);
}

void ficomp_m16int(unsigned slot);
#pragma aux ficomp_m16int parm [edi] aborts modify exact [eax edx];
void ficomp_m16int(unsigned slot)
{
    RegisterWord bits, scratch, top, condition;
    bits = x87_memory_word();
    scratch = X87_TEMP;
    extend_word_compare_integer(bits, scratch);
    top = x87_left(X87_SLOT(slot));
    scratch = X87_TEMP;
    condition = compare_word_extended(top, scratch);
    update_word_compare_flags_pop(condition);
}
