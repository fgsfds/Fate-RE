#include "emuframe.h"

extern RegisterWord compare_extended_from_c(RegisterWord left, RegisterWord right);
#pragma aux compare_extended_from_c "compare_extended" parm [eax] [edx] value [eax] modify exact [eax edx];

extern void update_flags_from_c(RegisterWord condition);
#pragma aux update_flags_from_c "update_flags" parm [eax] aborts modify exact [];

void fucom_sti(unsigned slot, unsigned peer);
#pragma aux fucom_sti parm [edi] [esi] aborts modify exact [eax edx];
void fucom_sti(unsigned slot, unsigned peer)
{
    RegisterWord left = x87_left(X87_SLOT(slot));
    RegisterWord right = X87_SLOT(x87_source_slot(peer));
    RegisterWord condition = compare_extended_from_c(left, right);
    update_flags_from_c(condition);
}
