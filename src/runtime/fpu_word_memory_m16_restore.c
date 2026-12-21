#include "emuframe.h"

/* EDX carries the rounding mode in DX; the callee reads only that low word. */
RegisterWord set_integer_rounding_control(void);
#pragma aux set_integer_rounding_control = "db 3eh" \
    "mov dx,word ptr [ebp]" "and dx,0c00h" value [edx] modify exact [edx];

/* Other C units declare the assembler symbol with one argument. */
extern void round_to_integer_with_control(RegisterWord address,
                                          RegisterWord rounding_control);
#pragma aux round_to_integer_with_control "round_to_integer" parm [eax] [edx] \
    modify exact [eax ebx ecx edx];

extern RegisterWord pack_signed_integer(RegisterWord address);
#pragma aux pack_signed_integer "pack_signed_integer" parm [eax] value [eax] \
    modify exact [eax];

/* Preserve the original register-to-register MOV and CMP encodings.
 * A signed value that cannot round-trip through AX stores 0x8000. */
unsigned short checked_signed_word(RegisterWord packed);
#pragma aux checked_signed_word = "db 8bh,0d0h" "cwde" \
    "db 3bh,0c2h" "je in_range" "mov ax,8000h" "in_range:" \
    parm [eax] value [ax] modify exact [eax edx];

void store_integer_word_es(unsigned short value);
#pragma aux store_integer_word_es = "db 26h" "mov [esi],ax" \
    parm [ax] modify exact [];

extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

void fistp_m16int(unsigned slot);
#pragma aux fistp_m16int parm [edi] aborts modify exact [eax ebx ecx edx];
void fistp_m16int(unsigned slot)
{
    RegisterWord address = x87_left(X87_SLOT(slot));
    RegisterWord packed;
    RegisterWord rounding_control;

    rounding_control = set_integer_rounding_control();
    round_to_integer_with_control(address, rounding_control);
    address = X87_SLOT(slot);
    packed = pack_signed_integer(address);
    store_integer_word_es(checked_signed_word(packed));
    mark_empty_and_pop();
}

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

void fist_m16int(unsigned slot);
#pragma aux fist_m16int parm [edi] aborts modify exact [eax ebx ecx edx];
void fist_m16int(unsigned slot)
{
    RegisterWord address, packed, rounding_control;

    save_extended_integer_state();
    address = x87_left(X87_SLOT(slot));
    rounding_control = set_integer_rounding_control();
    round_to_integer_with_control(address, rounding_control);
    address = X87_SLOT(slot);
    packed = pack_signed_integer(address);
    store_integer_word_es(checked_signed_word(packed));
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

void fild_m16int(RegisterWord top);
#pragma aux fild_m16int parm [edi] aborts \
    modify exact [eax ebx ecx edx edi];
void fild_m16int(RegisterWord top)
{
    RegisterWord operand, destination;

    top = previous_integer_top(top);
    update_integer_top_status(top);
    clear_previous_integer_tag(top);
    operand = x87_memory_word();
    destination = x87_right(top);
    extend_integer_for_fild(operand, destination);
    dispatch_next_fpu_instruction();
}

extern void extend_unsigned_integer_for_fild(RegisterWord value,
                                              RegisterWord destination);
#pragma aux extend_unsigned_integer_for_fild "extend_unsigned_entry" \
    parm [eax] [edx] modify exact [eax ebx ecx edx];

void load_integer_low_dword(RegisterWord top);
#pragma aux load_integer_low_dword parm [edi] aborts \
    modify exact [eax ebx ecx edx edi];
void load_integer_low_dword(RegisterWord top)
{
    RegisterWord operand, destination;

    top = previous_integer_top(top);
    update_integer_top_status(top);
    clear_previous_integer_tag(top);
    operand = x87_memory_low();
    destination = x87_right(top);
    extend_unsigned_integer_for_fild(operand, destination);
    dispatch_next_fpu_instruction();
}
