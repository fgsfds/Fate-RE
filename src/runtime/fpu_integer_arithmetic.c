typedef unsigned long RegisterWord;

RegisterWord current_integer_memory_operand(void);
#pragma aux current_integer_memory_operand = "db 26h,8bh,06h" \
    value [eax] modify exact [eax];

RegisterWord current_integer_scratch_edx(void);
#pragma aux current_integer_scratch_edx = "db 8dh,55h,6ch" \
    value [edx] modify exact [edx];

RegisterWord current_integer_top_eax(void);
#pragma aux current_integer_top_eax = "db 8dh,44h,2fh,1ch" \
    value [eax] modify exact [eax];

RegisterWord current_integer_scratch_eax(void);
#pragma aux current_integer_scratch_eax = "db 8dh,45h,6ch" \
    value [eax] modify exact [eax];

RegisterWord current_integer_top_edx(void);
#pragma aux current_integer_top_edx = "db 8dh,54h,2fh,1ch" \
    value [edx] modify exact [edx];

RegisterWord current_integer_top_ebx(void);
#pragma aux current_integer_top_ebx = "db 8dh,5ch,2fh,1ch" \
    value [ebx] modify exact [ebx];

extern void extend_integer_from_c(RegisterWord value, RegisterWord destination);
#pragma aux extend_integer_from_c "extend_integer" parm [eax] [edx] \
    modify exact [eax edx];

extern void add_extended_from_c(RegisterWord left, RegisterWord right,
                                RegisterWord destination);
#pragma aux add_extended_from_c "add_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void multiply_extended_from_c(RegisterWord left, RegisterWord right,
                                     RegisterWord destination);
#pragma aux multiply_extended_from_c "multiply_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void subtract_extended_from_c(RegisterWord left, RegisterWord right,
                                     RegisterWord destination);
#pragma aux subtract_extended_from_c "subtract_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void divide_extended_from_c(RegisterWord left, RegisterWord right,
                                   RegisterWord destination);
#pragma aux divide_extended_from_c "divide_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

void dispatch_integer_arithmetic(void);
#pragma aux dispatch_integer_arithmetic = "db 3eh,0ffh,65h,76h" aborts modify exact [];

void fiadd_m32int(void);
#pragma aux fiadd_m32int aborts modify exact [eax ebx ecx edx];
void fiadd_m32int(void)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = current_integer_memory_operand();
    scratch = current_integer_scratch_edx();
    extend_integer_from_c(bits, scratch);
    left = current_integer_top_eax();
    right = current_integer_scratch_edx();
    destination = current_integer_top_ebx();
    add_extended_from_c(left, right, destination);
    dispatch_integer_arithmetic();
}

void fimul_m32int(void);
#pragma aux fimul_m32int aborts modify exact [eax ebx ecx edx];
void fimul_m32int(void)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = current_integer_memory_operand();
    scratch = current_integer_scratch_edx();
    extend_integer_from_c(bits, scratch);
    left = current_integer_top_eax();
    right = current_integer_scratch_edx();
    destination = current_integer_top_ebx();
    multiply_extended_from_c(left, right, destination);
    dispatch_integer_arithmetic();
}

void fisub_m32int(void);
#pragma aux fisub_m32int aborts modify exact [eax ebx ecx edx];
void fisub_m32int(void)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = current_integer_memory_operand();
    scratch = current_integer_scratch_edx();
    extend_integer_from_c(bits, scratch);
    left = current_integer_top_eax();
    right = current_integer_scratch_edx();
    destination = current_integer_top_ebx();
    subtract_extended_from_c(left, right, destination);
    dispatch_integer_arithmetic();
}

void fisubr_m32int(void);
#pragma aux fisubr_m32int aborts modify exact [eax ebx ecx edx];
void fisubr_m32int(void)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = current_integer_memory_operand();
    scratch = current_integer_scratch_edx();
    extend_integer_from_c(bits, scratch);
    left = current_integer_scratch_eax();
    right = current_integer_top_edx();
    destination = current_integer_top_ebx();
    subtract_extended_from_c(left, right, destination);
    dispatch_integer_arithmetic();
}

void fidiv_m32int(void);
#pragma aux fidiv_m32int aborts modify exact [eax ebx ecx edx];
void fidiv_m32int(void)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = current_integer_memory_operand();
    scratch = current_integer_scratch_edx();
    extend_integer_from_c(bits, scratch);
    left = current_integer_top_eax();
    right = current_integer_scratch_edx();
    destination = current_integer_top_ebx();
    divide_extended_from_c(left, right, destination);
    dispatch_integer_arithmetic();
}

void fidivr_m32int(void);
#pragma aux fidivr_m32int aborts modify exact [eax ebx ecx edx];
void fidivr_m32int(void)
{
    RegisterWord bits, scratch, left, right, destination;
    bits = current_integer_memory_operand();
    scratch = current_integer_scratch_edx();
    extend_integer_from_c(bits, scratch);
    left = current_integer_scratch_eax();
    right = current_integer_top_edx();
    destination = current_integer_top_ebx();
    divide_extended_from_c(left, right, destination);
    dispatch_integer_arithmetic();
}
