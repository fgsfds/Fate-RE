typedef unsigned long RegisterWord;

RegisterWord single_operand_from_es(void);
#pragma aux single_operand_from_es = "db 26h,8bh,06h" \
    value [eax] modify exact [eax];

RegisterWord single_scratch_address(void);
#pragma aux single_scratch_address = "db 8dh,55h,6ch" \
    value [edx] modify exact [edx];

RegisterWord single_top_address(void);
#pragma aux single_top_address = "db 8dh,44h,2fh,1ch" \
    value [eax] modify exact [eax];

RegisterWord single_destination_address(void);
#pragma aux single_destination_address = "db 8dh,5ch,2fh,1ch" \
    value [ebx] modify exact [ebx];

RegisterWord single_scratch_address_eax(void);
#pragma aux single_scratch_address_eax = "db 8dh,45h,6ch" \
    value [eax] modify exact [eax];

RegisterWord single_top_address_edx(void);
#pragma aux single_top_address_edx = "db 8dh,54h,2fh,1ch" \
    value [edx] modify exact [edx];

extern void extend_single_for_memory(RegisterWord value,
                                     RegisterWord destination);
#pragma aux extend_single_for_memory "extend_single" parm [eax] [edx] \
    modify exact [eax ebx ecx edx];

extern void add_extended_for_single(RegisterWord left, RegisterWord right,
                                    RegisterWord destination);
#pragma aux add_extended_for_single "add_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void multiply_extended_for_single(RegisterWord left, RegisterWord right,
                                         RegisterWord destination);
#pragma aux multiply_extended_for_single "multiply_extended" \
    parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx];

extern void subtract_extended_for_single(RegisterWord left, RegisterWord right,
                                         RegisterWord destination);
#pragma aux subtract_extended_for_single "subtract_extended" \
    parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx];

extern void divide_extended_for_single(RegisterWord left, RegisterWord right,
                                       RegisterWord destination);
#pragma aux divide_extended_for_single "divide_extended" \
    parm [eax] [edx] [ebx] modify exact [eax ebx ecx edx];

void dispatch_single_arithmetic(void);
#pragma aux dispatch_single_arithmetic = "db 3eh,0ffh,65h,76h" \
    aborts modify exact [];

void fadd_m32real(void);
#pragma aux fadd_m32real aborts modify exact [eax ebx ecx edx];
void fadd_m32real(void)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = single_operand_from_es();
    scratch = single_scratch_address();
    extend_single_for_memory(operand, scratch);
    left = single_top_address();
    right = single_scratch_address();
    destination = single_destination_address();
    add_extended_for_single(left, right, destination);
    dispatch_single_arithmetic();
}

void fmul_m32real(void);
#pragma aux fmul_m32real aborts modify exact [eax ebx ecx edx];
void fmul_m32real(void)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = single_operand_from_es();
    scratch = single_scratch_address();
    extend_single_for_memory(operand, scratch);
    left = single_top_address();
    right = single_scratch_address();
    destination = single_destination_address();
    multiply_extended_for_single(left, right, destination);
    dispatch_single_arithmetic();
}

void fsub_m32real(void);
#pragma aux fsub_m32real aborts modify exact [eax ebx ecx edx];
void fsub_m32real(void)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = single_operand_from_es();
    scratch = single_scratch_address();
    extend_single_for_memory(operand, scratch);
    left = single_top_address();
    right = single_scratch_address();
    destination = single_destination_address();
    subtract_extended_for_single(left, right, destination);
    dispatch_single_arithmetic();
}

void fsubr_m32real(void);
#pragma aux fsubr_m32real aborts modify exact [eax ebx ecx edx];
void fsubr_m32real(void)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = single_operand_from_es();
    scratch = single_scratch_address();
    extend_single_for_memory(operand, scratch);
    left = single_scratch_address_eax();
    right = single_top_address_edx();
    destination = single_destination_address();
    subtract_extended_for_single(left, right, destination);
    dispatch_single_arithmetic();
}

void fdiv_m32real(void);
#pragma aux fdiv_m32real aborts modify exact [eax ebx ecx edx];
void fdiv_m32real(void)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = single_operand_from_es();
    scratch = single_scratch_address();
    extend_single_for_memory(operand, scratch);
    left = single_top_address();
    right = single_scratch_address();
    destination = single_destination_address();
    divide_extended_for_single(left, right, destination);
    dispatch_single_arithmetic();
}

void fdivr_m32real(void);
#pragma aux fdivr_m32real aborts modify exact [eax ebx ecx edx];
void fdivr_m32real(void)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = single_operand_from_es();
    scratch = single_scratch_address();
    extend_single_for_memory(operand, scratch);
    left = single_scratch_address_eax();
    right = single_top_address_edx();
    destination = single_destination_address();
    divide_extended_for_single(left, right, destination);
    dispatch_single_arithmetic();
}

extern const unsigned short x87_previous_top[], x87_top_bits[], x87_tag_clear[];

RegisterWord previous_single_top(RegisterWord top);
#pragma aux previous_single_top = "movzx edi,word ptr cs:[edi+x87_previous_top]" \
    parm [edi] value [edi] modify exact [edi];

void update_single_top_status(RegisterWord top);
#pragma aux update_single_top_status = "db 2eh" \
    "mov bx,word ptr [edi+x87_top_bits]" "db 3eh" \
    "and word ptr [ebp+4],0c7ffh" "db 3eh" \
    "or word ptr [ebp+4],bx" parm [edi] modify exact [ebx];

void clear_previous_single_tag(RegisterWord top);
#pragma aux clear_previous_single_tag = "db 2eh" \
    "mov bx,word ptr [edi+x87_tag_clear]" "db 3eh" \
    "and word ptr [ebp+8],bx" parm [edi] modify exact [ebx];

RegisterWord current_single_operand_from_es(void);
#pragma aux current_single_operand_from_es = "db 26h,8bh,06h" \
    value [eax] modify exact [eax];

RegisterWord current_single_top_address_edx(RegisterWord top);
#pragma aux current_single_top_address_edx = "db 8dh,54h,2fh,1ch" \
    parm [edi] value [edx] modify exact [edx];

extern void extend_single_for_fld(RegisterWord value, RegisterWord destination);
#pragma aux extend_single_for_fld "extend_single" parm [eax] [edx] \
    modify exact [eax edx];

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts modify exact [];

void fld_m32real(RegisterWord top);
#pragma aux fld_m32real parm [edi] aborts \
    modify exact [eax ebx ecx edx edi];
void fld_m32real(RegisterWord top)
{
    RegisterWord operand, destination;

    top = previous_single_top(top);
    update_single_top_status(top);
    clear_previous_single_tag(top);
    operand = current_single_operand_from_es();
    destination = current_single_top_address_edx(top);
    extend_single_for_fld(operand, destination);
    decode_next();
}
