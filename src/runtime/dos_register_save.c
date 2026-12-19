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

extern volatile DpmiRegisters *interrupt_input(void);
#pragma aux interrupt_input = "" value [edi] modify exact [];
extern void input_eax(unsigned long), input_ebx(unsigned long), input_ecx(unsigned long);
extern void input_edx(unsigned long), input_esi(unsigned long), input_edi(unsigned long);
#pragma aux input_eax = "" parm [eax] modify exact [eax];
#pragma aux input_ebx = "" parm [ebx] modify exact [ebx];
#pragma aux input_ecx = "" parm [ecx] modify exact [ecx];
#pragma aux input_edx = "" parm [edx] modify exact [edx];
#pragma aux input_esi = "" parm [esi] modify exact [esi];
#pragma aux input_edi = "" parm [edi] modify exact [edi];
void load_saved_interrupt_registers(void);
#pragma aux load_saved_interrupt_registers modify exact [eax ebx ecx edx esi edi];
void load_saved_interrupt_registers(void)
{
    volatile DpmiRegisters *in = interrupt_input();
    input_eax(in->eax.value);
    input_ebx(in->ebx.value);
    input_ecx(in->ecx.value);
    input_edx(in->edx.value);
    input_esi(in->esi.value);
    input_edi(in->edi.value);
}


