#include "emuframe.h"

extern RegisterWord pack_single_from_c(RegisterWord address);
#pragma aux pack_single_from_c "pack_single" parm [eax] value [eax] \
    modify exact [eax edx];

void store_single_result_es(RegisterWord value);
#pragma aux store_single_result_es = "mov es:[esi],eax" parm [eax] modify exact [];

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts modify exact [];

extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

void fst_m32real(unsigned slot);
#pragma aux fst_m32real parm [edi] aborts modify exact [eax edx];
void fst_m32real(unsigned slot)
{
    RegisterWord value = pack_single_from_c(x87_left(X87_SLOT(slot)));
    store_single_result_es(value);
    decode_next();
}

void fstp_m32real(unsigned slot);
#pragma aux fstp_m32real parm [edi] aborts modify exact [eax edx];
void fstp_m32real(unsigned slot)
{
    RegisterWord value = pack_single_from_c(x87_left(X87_SLOT(slot)));
    store_single_result_es(value);
    mark_empty_and_pop();
}
