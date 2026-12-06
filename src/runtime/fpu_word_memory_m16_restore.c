typedef unsigned long RegisterWord;

RegisterWord current_integer_store_address(void);
#pragma aux current_integer_store_address = "db 8dh,44h,2fh,1ch" \
    value [eax] modify exact [eax];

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

unsigned short checked_signed_word(RegisterWord packed);
#pragma aux checked_signed_word = "db 8bh,0d0h" "cwde" \
    "db 3bh,0c2h,74h,04h,66h,0b8h,00h,80h" \
    parm [eax] value [ax] modify exact [eax edx];

void store_integer_word_es(unsigned short value);
#pragma aux store_integer_word_es = "db 26h,66h,89h,06h" \
    parm [ax] modify exact [];

extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

void fistp_m16int(void);
#pragma aux fistp_m16int aborts modify exact [eax ebx ecx edx];
void fistp_m16int(void)
{
    RegisterWord address = current_integer_store_address();
    RegisterWord packed;
    RegisterWord rounding_control;

    rounding_control = set_integer_rounding_control();
    round_to_integer_with_control(address, rounding_control);
    address = current_integer_store_address();
    packed = pack_signed_integer(address);
    store_integer_word_es(checked_signed_word(packed));
    mark_empty_and_pop();
}