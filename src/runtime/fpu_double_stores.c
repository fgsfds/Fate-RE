#include "emuframe.h"

/* The converter returns the low 32 bits in EAX and the high 32 bits in EDX. */
extern RegisterWord pack_double_from_c(RegisterWord address);
#pragma aux pack_double_from_c "pack_double" parm [eax] value [eax] modify exact [eax edx];

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts modify exact [];

extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

void fst_m64real(unsigned slot);
#pragma aux fst_m64real parm [edi] aborts modify exact [eax edx];
void fst_m64real(unsigned slot)
{
    RegisterWord low = pack_double_from_c(x87_left(X87_SLOT(slot)));
    x87_operand()[0] = low;
    x87_operand()[1] = x87_result_high();
    decode_next();
}

void fstp_m64real(unsigned slot);
#pragma aux fstp_m64real parm [edi] aborts modify exact [eax edx];
void fstp_m64real(unsigned slot)
{
    RegisterWord low = pack_double_from_c(x87_left(X87_SLOT(slot)));
    x87_operand()[0] = low;
    x87_operand()[1] = x87_result_high();
    mark_empty_and_pop();
}
