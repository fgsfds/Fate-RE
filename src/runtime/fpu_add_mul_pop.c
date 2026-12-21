/* The arithmetic result replaces ST(i) before the decoder pops ST(0).
 * Both arguments are byte offsets in the emulator register stack.
 * Export the names already used by the register dispatch table. */
#include "emupop.h"

extern void add_extended_x87(RegisterWord left, RegisterWord right,
                             RegisterWord destination);
#pragma aux add_extended_x87 "add_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void multiply_extended_x87(RegisterWord left, RegisterWord right,
                                  RegisterWord destination);
#pragma aux multiply_extended_x87 "multiply_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

#pragma aux faddp "x87_target_faddp_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx edi];
void faddp(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(peer));
    right = x87_high(X87_SLOT(top));
    destination = X87_SLOT(x87_source_slot(peer));
    add_extended_x87(left, right, destination);
    X87_POP(top);
    x87_continue();
}

#pragma aux fmulp "x87_target_fmulp_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx edi];
void fmulp(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(peer));
    right = x87_high(X87_SLOT(top));
    destination = X87_SLOT(x87_source_slot(peer));
    multiply_extended_x87(left, right, destination);
    X87_POP(top);
    x87_continue();
}
