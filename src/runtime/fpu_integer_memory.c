#include "emuframe.h"

void set_integer_rounding_control(void);
#pragma aux set_integer_rounding_control = "db 3eh" \
    "mov dx,word ptr [ebp]" "and dx,0c00h" modify exact [edx];

extern void round_to_integer(RegisterWord address);
#pragma aux round_to_integer "round_to_integer" parm [eax] \
    modify exact [eax ebx ecx edx];

extern RegisterWord pack_signed_integer(RegisterWord address);
#pragma aux pack_signed_integer "pack_signed_integer" parm [eax] value [eax] \
    modify exact [eax];

void store_integer_result_es(RegisterWord value);
#pragma aux store_integer_result_es = "mov es:[esi],eax" parm [eax] modify exact [];

extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

/* Reserve EAX through the save. Otherwise Watcom forms part of the
 * rounding address before saving the original ten bytes. */
void save_extended_integer_state(void);
#pragma aux save_extended_integer_state = \
    "lea ebx,[edi+ebp*1+1ch]" "push dword ptr [ebx]" \
    "push dword ptr [ebx+4]" "push dword ptr [ebx+6]" \
    modify exact [eax ebx];

void restore_extended_integer_state(void);
#pragma aux restore_extended_integer_state = \
    "lea ebx,[edi+ebp*1+1ch]" "pop dword ptr [ebx+6]" \
    "pop dword ptr [ebx+4]" "pop dword ptr [ebx]" \
    modify exact [ebx];

extern void dispatch_next_fpu_instruction(void);
#pragma aux dispatch_next_fpu_instruction "decode_next" aborts modify exact [];

void fistp_m32int(unsigned slot);
#pragma aux fistp_m32int parm [edi] aborts modify exact [eax ebx ecx edx];
void fistp_m32int(unsigned slot)
{
    RegisterWord address = x87_left(X87_SLOT(slot));
    set_integer_rounding_control();
    round_to_integer(address);
    address = X87_SLOT(slot);
    store_integer_result_es(pack_signed_integer(address));
    mark_empty_and_pop();
}

void fist_m32int(unsigned slot);
#pragma aux fist_m32int parm [edi] aborts modify exact [eax ebx ecx edx];
void fist_m32int(unsigned slot)
{
    RegisterWord address;

    save_extended_integer_state();
    address = x87_left(X87_SLOT(slot));
    set_integer_rounding_control();
    round_to_integer(address);
    address = X87_SLOT(slot);
    store_integer_result_es(pack_signed_integer(address));
    restore_extended_integer_state();
    dispatch_next_fpu_instruction();
}

extern const unsigned short x87_previous_top[], x87_top_bits[], x87_tag_clear[];

RegisterWord previous_integer_top(RegisterWord top);
#pragma aux previous_integer_top = \
    "movzx edi,word ptr cs:[edi+x87_previous_top]" \
    parm [edi] value [edi] modify exact [edi];

void update_integer_top_status(RegisterWord top);
#pragma aux update_integer_top_status = "db 2eh" \
    "mov bx,word ptr [edi+x87_top_bits]" "db 3eh" \
    "and word ptr [ebp+4],0c7ffh" "db 3eh" \
    "or word ptr [ebp+4],bx" parm [edi] modify exact [ebx];

void clear_previous_integer_tag(RegisterWord top);
#pragma aux clear_previous_integer_tag = "db 2eh" \
    "mov bx,word ptr [edi+x87_tag_clear]" "db 3eh" \
    "and word ptr [ebp+8],bx" parm [edi] modify exact [ebx];

extern void extend_integer_for_fild(RegisterWord value, RegisterWord destination);
#pragma aux extend_integer_for_fild "extend_integer" parm [eax] [edx] \
    modify exact [eax ebx ecx edx];

void fild_m32int(RegisterWord top);
#pragma aux fild_m32int parm [edi] aborts \
    modify exact [eax ebx ecx edx edi];
void fild_m32int(RegisterWord top)
{
    RegisterWord operand, destination;

    top = previous_integer_top(top);
    update_integer_top_status(top);
    clear_previous_integer_tag(top);
    operand = x87_memory_low();
    destination = x87_right(top);
    extend_integer_for_fild(operand, destination);
    dispatch_next_fpu_instruction();
}
