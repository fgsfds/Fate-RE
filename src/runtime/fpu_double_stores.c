#include "emuframe.h"

extern void pack_double_from_c(RegisterWord address);
#pragma aux pack_double_from_c "pack_double" parm [eax] modify exact [eax edx];

void store_double_result_es(void);
#pragma aux store_double_result_es = "mov es:[esi],eax" "mov es:[esi+4],edx" \
    modify exact [eax edx];

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts modify exact [];

extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

void fst_m64real(unsigned slot);
#pragma aux fst_m64real parm [edi] aborts modify exact [eax edx];
void fst_m64real(unsigned slot)
{
    pack_double_from_c(x87_left(X87_SLOT(slot)));
    store_double_result_es();
    decode_next();
}

void fstp_m64real(unsigned slot);
#pragma aux fstp_m64real parm [edi] aborts modify exact [eax edx];
void fstp_m64real(unsigned slot)
{
    pack_double_from_c(x87_left(X87_SLOT(slot)));
    store_double_result_es();
    mark_empty_and_pop();
}
