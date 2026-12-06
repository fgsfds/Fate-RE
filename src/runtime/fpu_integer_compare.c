typedef unsigned long RegisterWord;

RegisterWord current_integer_memory_operand(void);
#pragma aux current_integer_memory_operand = "db 26h,8bh,06h" \
    value [eax] modify exact [eax];

RegisterWord current_single_scratch(void);
#pragma aux current_single_scratch = "db 8dh,55h,6ch" \
    value [edx] modify exact [edx];

RegisterWord current_single_stack_value(void);
#pragma aux current_single_stack_value = "db 8dh,44h,2fh,1ch" \
    value [eax] modify exact [eax];

extern void extend_integer_from_c(RegisterWord value, RegisterWord destination);
#pragma aux extend_integer_from_c "extend_integer" parm [eax] [edx] modify exact [eax edx];

extern RegisterWord compare_extended_from_c(RegisterWord left, RegisterWord right);
#pragma aux compare_extended_from_c "compare_extended" parm [eax] [edx] value [eax] \
    modify exact [eax edx];

extern void update_flags_from_c(RegisterWord condition);
#pragma aux update_flags_from_c "update_flags" parm [eax] aborts modify exact [];

extern void update_flags_pop_from_c(RegisterWord condition);
#pragma aux update_flags_pop_from_c "update_flags_pop" parm [eax] aborts modify exact [];

void ficom_m32int(void);
#pragma aux ficom_m32int aborts modify exact [eax edx];
void ficom_m32int(void)
{
    RegisterWord bits, scratch, top, condition;
    bits = current_integer_memory_operand();
    scratch = current_single_scratch();
    extend_integer_from_c(bits, scratch);
    top = current_single_stack_value();
    scratch = current_single_scratch();
    condition = compare_extended_from_c(top, scratch);
    update_flags_from_c(condition);
}

void ficomp_m32int(void);
#pragma aux ficomp_m32int aborts modify exact [eax edx];
void ficomp_m32int(void)
{
    RegisterWord bits, scratch, top, condition;
    bits = current_integer_memory_operand();
    scratch = current_single_scratch();
    extend_integer_from_c(bits, scratch);
    top = current_single_stack_value();
    scratch = current_single_scratch();
    condition = compare_extended_from_c(top, scratch);
    update_flags_pop_from_c(condition);
}
