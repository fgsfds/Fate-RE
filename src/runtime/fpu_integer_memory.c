typedef unsigned long RegisterWord;

RegisterWord current_integer_store_address(void);
#pragma aux current_integer_store_address = "db 8dh,44h,2fh,1ch" \
    value [eax] modify exact [eax];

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
#pragma aux store_integer_result_es = "db 26h,89h,06h" parm [eax] modify exact [];

extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

void save_extended_integer_state(void);
#pragma aux save_extended_integer_state = \
    "lea ebx,[edi+ebp*1+1ch]" "push dword ptr [ebx]" \
    "push dword ptr [ebx+4]" "push dword ptr [ebx+6]" \
    modify exact [ebx];

void restore_extended_integer_state(void);
#pragma aux restore_extended_integer_state = \
    "lea ebx,[edi+ebp*1+1ch]" "pop dword ptr [ebx+6]" \
    "pop dword ptr [ebx+4]" "pop dword ptr [ebx]" \
    modify exact [ebx];

extern void dispatch_next_fpu_instruction(void);
#pragma aux dispatch_next_fpu_instruction "decode_next" aborts modify exact [];

void fistp_m32int(void);
#pragma aux fistp_m32int aborts modify exact [eax ebx ecx edx];
void fistp_m32int(void)
{
    RegisterWord address = current_integer_store_address();
    set_integer_rounding_control();
    round_to_integer(address);
    address = current_integer_store_address();
    store_integer_result_es(pack_signed_integer(address));
    mark_empty_and_pop();
}

void fist_m32int(void);
#pragma aux fist_m32int aborts modify exact [eax ebx ecx edx];
void fist_m32int(void)
{
    RegisterWord address;

    save_extended_integer_state();
    address = current_integer_store_address();
    set_integer_rounding_control();
    round_to_integer(address);
    address = current_integer_store_address();
    store_integer_result_es(pack_signed_integer(address));
    restore_extended_integer_state();
    dispatch_next_fpu_instruction();
}
