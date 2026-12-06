typedef unsigned long RegisterWord;

RegisterWord current_double_store_address(void);
#pragma aux current_double_store_address = "db 8dh,44h,2fh,1ch" \
    value [eax] modify exact [eax];

extern void pack_double_from_c(RegisterWord address);
#pragma aux pack_double_from_c "pack_double" parm [eax] modify exact [eax edx];

void store_double_result_es(void);
#pragma aux store_double_result_es = "db 26h,89h,06h" "db 26h,89h,56h,04h" \
    modify exact [eax edx];

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts modify exact [];

extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

void fst_m64real(void);
#pragma aux fst_m64real aborts modify exact [eax edx];
void fst_m64real(void)
{
    pack_double_from_c(current_double_store_address());
    store_double_result_es();
    decode_next();
}

void fstp_m64real(void);
#pragma aux fstp_m64real aborts modify exact [eax edx];
void fstp_m64real(void)
{
    pack_double_from_c(current_double_store_address());
    store_double_result_es();
    mark_empty_and_pop();
}
