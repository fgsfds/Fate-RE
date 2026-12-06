typedef unsigned long RegisterWord;

RegisterWord current_double_low(void);
#pragma aux current_double_low = "db 26h,8bh,06h" value [eax] modify exact [eax];

RegisterWord current_double_high(void);
#pragma aux current_double_high = "db 26h,8bh,56h,04h" value [edx] modify exact [edx];

RegisterWord current_double_scratch_ebx(void);
#pragma aux current_double_scratch_ebx = "db 8dh,5dh,6ch" value [ebx] modify exact [ebx];

extern void extend_double_from_c(RegisterWord low, RegisterWord high,
                                 RegisterWord destination);
#pragma aux extend_double_from_c "extend_double" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

RegisterWord current_double_stack_value(void);
#pragma aux current_double_stack_value = "db 8dh,44h,2fh,1ch" \
    value [eax] modify exact [eax];

RegisterWord current_double_scratch_edx(void);
#pragma aux current_double_scratch_edx = "db 8dh,55h,6ch" \
    value [edx] modify exact [edx];

extern RegisterWord compare_extended_from_c(RegisterWord left, RegisterWord right);
#pragma aux compare_extended_from_c "compare_extended" parm [eax] [edx] value [eax] \
    modify exact [eax edx];

extern void update_flags_from_c(RegisterWord condition);
#pragma aux update_flags_from_c "update_flags" parm [eax] aborts modify exact [];

extern void update_flags_pop_from_c(RegisterWord condition);
#pragma aux update_flags_pop_from_c "update_flags_pop" parm [eax] aborts modify exact [];

void fcom_m64real(void);
#pragma aux fcom_m64real aborts modify exact [eax ebx ecx edx];
void fcom_m64real(void)
{
    RegisterWord low, high, scratch, top, condition;
    low = current_double_low();
    high = current_double_high();
    scratch = current_double_scratch_ebx();
    extend_double_from_c(low, high, scratch);
    top = current_double_stack_value();
    scratch = current_double_scratch_edx();
    condition = compare_extended_from_c(top, scratch);
    update_flags_from_c(condition);
}

void fcomp_m64real(void);
#pragma aux fcomp_m64real aborts modify exact [eax ebx ecx edx];
void fcomp_m64real(void)
{
    RegisterWord low, high, scratch, top, condition;
    low = current_double_low();
    high = current_double_high();
    scratch = current_double_scratch_ebx();
    extend_double_from_c(low, high, scratch);
    top = current_double_stack_value();
    scratch = current_double_scratch_edx();
    condition = compare_extended_from_c(top, scratch);
    update_flags_pop_from_c(condition);
}
