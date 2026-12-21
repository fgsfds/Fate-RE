#include "emuframe.h"

void set_integer_rounding_control(void);
#pragma aux set_integer_rounding_control = "db 3eh" \
    "mov dx,word ptr [ebp]" "and dx,0c00h" modify exact [edx];

extern void round_to_integer(RegisterWord address);
#pragma aux round_to_integer "round_to_integer" parm [eax] \
    modify exact [eax ebx ecx edx];

extern RegisterWord pack_unsigned_integer(RegisterWord address);
#pragma aux pack_unsigned_integer "pack_unsigned_integer" parm [eax] value [eax] \
    modify exact [eax];

void store_integer_result_es(RegisterWord value);
#pragma aux store_integer_result_es = "mov es:[esi],eax" parm [eax] modify exact [];

extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

void store_integer_low_dword(unsigned slot);
#pragma aux store_integer_low_dword parm [edi] aborts modify exact [eax ebx ecx edx];
void store_integer_low_dword(unsigned slot)
{
    RegisterWord address = x87_left(X87_SLOT(slot));
    set_integer_rounding_control();
    round_to_integer(address);
    address = X87_SLOT(slot);
    store_integer_result_es(pack_unsigned_integer(address));
    mark_empty_and_pop();
}
