#include "emuframe.h"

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

void fadd_m32real(unsigned slot);
#pragma aux fadd_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fadd_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = x87_memory_low();
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = x87_destination();
    add_extended_for_single(left, right, destination);
    x87_continue();
}

void fmul_m32real(unsigned slot);
#pragma aux fmul_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fmul_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = x87_memory_low();
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = x87_destination();
    multiply_extended_for_single(left, right, destination);
    x87_continue();
}

void fsub_m32real(unsigned slot);
#pragma aux fsub_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fsub_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = x87_memory_low();
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = x87_destination();
    subtract_extended_for_single(left, right, destination);
    x87_continue();
}

void fsubr_m32real(unsigned slot);
#pragma aux fsubr_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fsubr_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = x87_memory_low();
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_TEMP);
    right = x87_right(slot);
    destination = x87_destination();
    subtract_extended_for_single(left, right, destination);
    x87_continue();
}

void fdiv_m32real(unsigned slot);
#pragma aux fdiv_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fdiv_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = x87_memory_low();
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_SLOT(slot));
    right = X87_TEMP;
    destination = x87_destination();
    divide_extended_for_single(left, right, destination);
    x87_continue();
}

void fdivr_m32real(unsigned slot);
#pragma aux fdivr_m32real parm [edi] aborts modify exact [eax ebx ecx edx];
void fdivr_m32real(unsigned slot)
{
    RegisterWord operand, scratch, left, right, destination;

    operand = x87_memory_low();
    scratch = X87_TEMP;
    extend_single_for_memory(operand, scratch);
    left = x87_left(X87_TEMP);
    right = x87_right(slot);
    destination = x87_destination();
    divide_extended_for_single(left, right, destination);
    x87_continue();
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
    operand = x87_memory_low();
    destination = x87_right(top);
    extend_single_for_fld(operand, destination);
    decode_next();
}
