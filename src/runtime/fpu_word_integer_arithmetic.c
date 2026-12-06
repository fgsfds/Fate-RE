typedef unsigned long RegisterWord;

RegisterWord current_word_integer_operand(void);
#pragma aux current_word_integer_operand = "db 26h,66h,8bh,06h" "cwde" \
    value [eax] modify exact [eax];

RegisterWord current_word_integer_scratch_edx(void);
#pragma aux current_word_integer_scratch_edx = "db 8dh,55h,6ch" \
    value [edx] modify exact [edx];

RegisterWord current_word_integer_top_eax(void);
#pragma aux current_word_integer_top_eax = "db 8dh,44h,2fh,1ch" \
    value [eax] modify exact [eax];

RegisterWord current_word_integer_scratch_eax(void);
#pragma aux current_word_integer_scratch_eax = "db 8dh,45h,6ch" \
    value [eax] modify exact [eax];

RegisterWord current_word_integer_top_edx(void);
#pragma aux current_word_integer_top_edx = "db 8dh,54h,2fh,1ch" \
    value [edx] modify exact [edx];

RegisterWord current_word_integer_top_ebx(void);
#pragma aux current_word_integer_top_ebx = "db 8dh,5ch,2fh,1ch" \
    value [ebx] modify exact [ebx];

extern void extend_word_integer_from_c(RegisterWord value, RegisterWord destination);
#pragma aux extend_word_integer_from_c "extend_integer" parm [eax] [edx] \
    modify exact [eax edx];

extern void add_word_extended_from_c(RegisterWord left, RegisterWord right,
                                     RegisterWord destination);
#pragma aux add_word_extended_from_c "add_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void multiply_word_extended_from_c(RegisterWord left, RegisterWord right,
                                          RegisterWord destination);
#pragma aux multiply_word_extended_from_c "multiply_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void subtract_word_extended_from_c(RegisterWord left, RegisterWord right,
                                          RegisterWord destination);
#pragma aux subtract_word_extended_from_c "subtract_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void divide_word_extended_from_c(RegisterWord left, RegisterWord right,
                                        RegisterWord destination);
#pragma aux divide_word_extended_from_c "divide_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

void dispatch_word_integer_arithmetic(void);
#pragma aux dispatch_word_integer_arithmetic = "db 3eh,0ffh,65h,76h" \
    aborts modify exact [];

void fiadd_m16int(void);
#pragma aux fiadd_m16int aborts modify exact [eax ebx ecx edx];
void fiadd_m16int(void)
{
    RegisterWord value, scratch, left, right, destination;
    value = current_word_integer_operand();
    scratch = current_word_integer_scratch_edx();
    extend_word_integer_from_c(value, scratch);
    left = current_word_integer_top_eax();
    right = current_word_integer_scratch_edx();
    destination = current_word_integer_top_ebx();
    add_word_extended_from_c(left, right, destination);
    dispatch_word_integer_arithmetic();
}

void fimul_m16int(void);
#pragma aux fimul_m16int aborts modify exact [eax ebx ecx edx];
void fimul_m16int(void)
{
    RegisterWord value, scratch, left, right, destination;
    value = current_word_integer_operand();
    scratch = current_word_integer_scratch_edx();
    extend_word_integer_from_c(value, scratch);
    left = current_word_integer_top_eax();
    right = current_word_integer_scratch_edx();
    destination = current_word_integer_top_ebx();
    multiply_word_extended_from_c(left, right, destination);
    dispatch_word_integer_arithmetic();
}

void fisub_m16int(void);
#pragma aux fisub_m16int aborts modify exact [eax ebx ecx edx];
void fisub_m16int(void)
{
    RegisterWord value, scratch, left, right, destination;
    value = current_word_integer_operand();
    scratch = current_word_integer_scratch_edx();
    extend_word_integer_from_c(value, scratch);
    left = current_word_integer_top_eax();
    right = current_word_integer_scratch_edx();
    destination = current_word_integer_top_ebx();
    subtract_word_extended_from_c(left, right, destination);
    dispatch_word_integer_arithmetic();
}

void fisubr_m16int(void);
#pragma aux fisubr_m16int aborts modify exact [eax ebx ecx edx];
void fisubr_m16int(void)
{
    RegisterWord value, scratch, left, right, destination;
    value = current_word_integer_operand();
    scratch = current_word_integer_scratch_edx();
    extend_word_integer_from_c(value, scratch);
    left = current_word_integer_scratch_eax();
    right = current_word_integer_top_edx();
    destination = current_word_integer_top_ebx();
    subtract_word_extended_from_c(left, right, destination);
    dispatch_word_integer_arithmetic();
}

void fidiv_m16int(void);
#pragma aux fidiv_m16int aborts modify exact [eax ebx ecx edx];
void fidiv_m16int(void)
{
    RegisterWord value, scratch, left, right, destination;
    value = current_word_integer_operand();
    scratch = current_word_integer_scratch_edx();
    extend_word_integer_from_c(value, scratch);
    left = current_word_integer_top_eax();
    right = current_word_integer_scratch_edx();
    destination = current_word_integer_top_ebx();
    divide_word_extended_from_c(left, right, destination);
    dispatch_word_integer_arithmetic();
}

void fidivr_m16int(void);
#pragma aux fidivr_m16int aborts modify exact [eax ebx ecx edx];
void fidivr_m16int(void)
{
    RegisterWord value, scratch, left, right, destination;
    value = current_word_integer_operand();
    scratch = current_word_integer_scratch_edx();
    extend_word_integer_from_c(value, scratch);
    left = current_word_integer_scratch_eax();
    right = current_word_integer_top_edx();
    destination = current_word_integer_top_ebx();
    divide_word_extended_from_c(left, right, destination);
    dispatch_word_integer_arithmetic();
}
