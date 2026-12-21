/* The arithmetic result replaces ST(i) before the decoder pops ST(0).
 * Both arguments are byte offsets in the emulator register stack.
 * Export the names already used by the register dispatch table. */
#include "emupop.h"

extern void subtract_extended_x87(RegisterWord left, RegisterWord right,
                                  RegisterWord destination);
#pragma aux subtract_extended_x87 "subtract_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void divide_extended_x87(RegisterWord left, RegisterWord right,
                                RegisterWord destination);
#pragma aux divide_extended_x87 "divide_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

#pragma aux fsubrp "x87_target_fsubrp_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx edi];
void fsubrp(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(top));
    right = x87_high(X87_SLOT(peer));
    destination = X87_SLOT(x87_source_slot(peer));
    subtract_extended_x87(left, right, destination);
    X87_POP(top);
    x87_continue();
}

#pragma aux fsubp "x87_target_fsubp_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx edi];
void fsubp(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(peer));
    right = x87_high(X87_SLOT(top));
    destination = X87_SLOT(x87_source_slot(peer));
    subtract_extended_x87(left, right, destination);
    X87_POP(top);
    x87_continue();
}

#pragma aux fdivrp "x87_target_fdivrp_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx edi];
void fdivrp(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(top));
    right = x87_high(X87_SLOT(peer));
    destination = X87_SLOT(x87_source_slot(peer));
    divide_extended_x87(left, right, destination);
    X87_POP(top);
    x87_continue();
}

#pragma aux fdivp "x87_target_fdivp_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx edi];
void fdivp(unsigned top, unsigned peer)
{
    RegisterWord left, right, destination;
    left = x87_left(X87_SLOT(peer));
    right = x87_high(X87_SLOT(top));
    destination = X87_SLOT(x87_source_slot(peer));
    divide_extended_x87(left, right, destination);
    X87_POP(top);
    x87_continue();
}
