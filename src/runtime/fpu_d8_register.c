/* Register D8 operations store the result at ST(0). The decoder supplies
 * byte offsets for ST(0) in EDI and ST(i) in ESI. Both comparisons instead
 * transfer the condition code to the decoder, optionally popping ST(0). */
#include "emureg.h"

extern void add_extended_x87(RegisterWord left, RegisterWord right,
                             RegisterWord destination);
#pragma aux add_extended_x87 "add_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void multiply_extended_x87(RegisterWord left, RegisterWord right,
                                  RegisterWord destination);
#pragma aux multiply_extended_x87 "multiply_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void subtract_extended_x87(RegisterWord left, RegisterWord right,
                                  RegisterWord destination);
#pragma aux subtract_extended_x87 "subtract_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void divide_extended_x87(RegisterWord left, RegisterWord right,
                                RegisterWord destination);
#pragma aux divide_extended_x87 "divide_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

#pragma aux fadd_st0_sti "x87_target_fadd_st0_sti_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx];
void fadd_st0_sti(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(top));
    right = X87_SLOT(peer);
    destination = X87_SLOT(top);
    add_extended_x87(left, right, destination);
    x87_continue();
}

#pragma aux fmul_st0_sti "x87_target_fmul_st0_sti_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx];
void fmul_st0_sti(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(top));
    right = X87_SLOT(peer);
    destination = X87_SLOT(top);
    multiply_extended_x87(left, right, destination);
    x87_continue();
}

#pragma aux fcom_sti "x87_target_fcom_sti_" parm [edi] [esi] aborts modify exact [eax edx];
void fcom_sti(unsigned top, unsigned peer)
{
    RegisterWord left = x87_left(X87_SLOT(top));
    RegisterWord right = X87_SLOT(x87_source_slot(peer));
    RegisterWord condition = compare_extended_from_c(left, right);
    update_flags_from_c(condition);
}

#pragma aux fcomp_sti "x87_target_fcomp_sti_" parm [edi] [esi] aborts modify exact [eax edx];
void fcomp_sti(unsigned top, unsigned peer)
{
    RegisterWord left = x87_left(X87_SLOT(top));
    RegisterWord right = X87_SLOT(x87_source_slot(peer));
    RegisterWord condition = compare_extended_from_c(left, right);
    update_flags_pop_from_c(condition);
}

#pragma aux fsub_st0_sti "x87_target_fsub_st0_sti_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx];
void fsub_st0_sti(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(top));
    right = X87_SLOT(peer);
    destination = X87_SLOT(top);
    subtract_extended_x87(left, right, destination);
    x87_continue();
}

#pragma aux fsubr_st0_sti "x87_target_fsubr_st0_sti_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx];
void fsubr_st0_sti(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(peer));
    right = X87_SLOT(top);
    destination = X87_SLOT(top);
    subtract_extended_x87(left, right, destination);
    x87_continue();
}

#pragma aux fdiv_st0_sti "x87_target_fdiv_st0_sti_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx];
void fdiv_st0_sti(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(top));
    right = X87_SLOT(peer);
    destination = X87_SLOT(top);
    divide_extended_x87(left, right, destination);
    x87_continue();
}

#pragma aux fdivr_st0_sti "x87_target_fdivr_st0_sti_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx];
void fdivr_st0_sti(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(peer));
    right = X87_SLOT(top);
    destination = X87_SLOT(top);
    divide_extended_x87(left, right, destination);
    x87_continue();
}
