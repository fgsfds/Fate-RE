typedef unsigned long RegisterWord;

RegisterWord current_word_integer_memory_operand(void);
#pragma aux current_word_integer_memory_operand = "db 26h,66h,8bh,06h" "cwde" \
    value [eax] modify exact [eax];

RegisterWord current_word_compare_scratch(void);
#pragma aux current_word_compare_scratch = "db 8dh,55h,6ch" \
    value [edx] modify exact [edx];

RegisterWord current_word_compare_stack_value(void);
#pragma aux current_word_compare_stack_value = "db 8dh,44h,2fh,1ch" \
    value [eax] modify exact [eax];

extern void extend_word_compare_integer(RegisterWord value, RegisterWord destination);
#pragma aux extend_word_compare_integer "extend_integer" parm [eax] [edx] \
    modify exact [eax edx];

extern RegisterWord compare_word_extended(RegisterWord left, RegisterWord right);
#pragma aux compare_word_extended "compare_extended" parm [eax] [edx] value [eax] \
    modify exact [eax edx];

extern void update_word_compare_flags(RegisterWord condition);
#pragma aux update_word_compare_flags "update_flags" parm [eax] aborts modify exact [];

extern void update_word_compare_flags_pop(RegisterWord condition);
#pragma aux update_word_compare_flags_pop "update_flags_pop" parm [eax] \
    aborts modify exact [];

void ficom_m16int(void);
#pragma aux ficom_m16int aborts modify exact [eax edx];
void ficom_m16int(void)
{
    RegisterWord bits, scratch, top, condition;
    bits = current_word_integer_memory_operand();
    scratch = current_word_compare_scratch();
    extend_word_compare_integer(bits, scratch);
    top = current_word_compare_stack_value();
    scratch = current_word_compare_scratch();
    condition = compare_word_extended(top, scratch);
    update_word_compare_flags(condition);
}

void ficomp_m16int(void);
#pragma aux ficomp_m16int aborts modify exact [eax edx];
void ficomp_m16int(void)
{
    RegisterWord bits, scratch, top, condition;
    bits = current_word_integer_memory_operand();
    scratch = current_word_compare_scratch();
    extend_word_compare_integer(bits, scratch);
    top = current_word_compare_stack_value();
    scratch = current_word_compare_scratch();
    condition = compare_word_extended(top, scratch);
    update_word_compare_flags_pop(condition);
}
