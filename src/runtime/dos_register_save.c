#include "dpmiregs.h"

/* Save the returned protected-mode registers in the DPMI result block. */
extern volatile DpmiRegisters *interrupt_result(void);
#pragma aux interrupt_result = "" value [edi] modify exact [];
extern unsigned result_eax(void), result_ebx(void), result_ecx(void), result_edx(void), result_esi(void);
#pragma aux result_eax = "" value [eax] modify exact [];
#pragma aux result_ebx = "" value [ebx] modify exact [];
#pragma aux result_ecx = "" value [ecx] modify exact [];
#pragma aux result_edx = "" value [edx] modify exact [];
#pragma aux result_esi = "" value [esi] modify exact [];
void save_interrupt_registers(void);
#pragma aux save_interrupt_registers modify exact [];
void save_interrupt_registers(void)
{
    volatile DpmiRegisters *out = interrupt_result();
    out->eax.value = result_eax();
    out->ebx.value = result_ebx();
    out->ecx.value = result_ecx();
    out->edx.value = result_edx();
    out->esi.value = result_esi();
}
