typedef unsigned long RegisterWord;

RegisterWord current_single_store_address(void);
#pragma aux current_single_store_address = "db 8dh,44h,2fh,1ch" \
    value [eax] modify exact [eax];

extern RegisterWord pack_single_from_c(RegisterWord address);
#pragma aux pack_single_from_c "pack_single" parm [eax] value [eax] \
    modify exact [eax edx];

void store_single_result_es(RegisterWord value);
#pragma aux store_single_result_es = "db 26h,89h,06h" parm [eax] modify exact [];

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts modify exact [];

extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

void fst_m32real(void);
#pragma aux fst_m32real aborts modify exact [eax edx];
void fst_m32real(void)
{
    RegisterWord value = pack_single_from_c(current_single_store_address());
    store_single_result_es(value);
    decode_next();
}

void fstp_m32real(void);
#pragma aux fstp_m32real aborts modify exact [eax edx];
void fstp_m32real(void)
{
    RegisterWord value = pack_single_from_c(current_single_store_address());
    store_single_result_es(value);
    mark_empty_and_pop();
}
