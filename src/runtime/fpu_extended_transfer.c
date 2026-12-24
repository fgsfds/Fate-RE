/* Full-precision transfers. Memory operands use ES:ESI. Register operands
 * use byte offsets in the decoder frame. Preserve the order of the three
 * individual accesses for overlapping or identical slots. */
#include "emureg.h"

#define MEMORY (*(volatile ExtendedValue *)x87_operand())

#pragma aux fld_m80real "x87_target_fld_m80real_" parm [edi] aborts modify exact [eax ebx edi];
void fld_m80real(unsigned top)
{
    EmulatorFrame *frame;
    RegisterWord part;
    unsigned short exp;
    X87_PUSH(top);
    part = x87_left(MEMORY.low);
    frame = value_frame(part);
    X87_FIELD_AT(frame, top).low = register_part();
    part = x87_left(MEMORY.high);
    frame = value_frame(part);
    X87_FIELD_AT(frame, top).high = register_part();
    exp = x87_word(MEMORY.exponent);
    frame = exponent_frame(exp);
    X87_FIELD_AT(frame, top).exponent = register_exponent();
    decode_next();
}

#pragma aux fstp_m80real "x87_target_fstp_m80real_" parm [edi] aborts modify exact [eax];
void fstp_m80real(unsigned top)
{
    RegisterWord part;
    unsigned short exp;
    part = x87_left(X87_VALUE(top).low);
    MEMORY.low = part;
    part = x87_left(X87_VALUE(top).high);
    MEMORY.high = part;
    exp = x87_word(X87_VALUE(top).exponent);
    MEMORY.exponent = exp;
    mark_empty_and_pop();
}

#pragma aux fld_sti "x87_target_fld_sti_" parm [edi] [esi] aborts modify exact [eax ebx edi];
void fld_sti(unsigned top, unsigned peer)
{
    X87_PUSH(top);
    top = x87_top_slot(top);
    X87_COPY_SLOT(top, peer);
    decode_next();
}

/* FXCH leaves ESI pointing to the peer and uses three memory exchanges.
 * Watcom otherwise splits the in-place address calculation into two ADDs. */
extern volatile ExtendedValue *x87_output(RegisterWord);
#pragma aux x87_output = "" parm [ebx] value [ebx] modify exact [];
extern volatile ExtendedValue *x87_input(unsigned);
#pragma aux x87_input = "lea esi,[esi+1ch+ebp]" parm [esi] value [esi] modify exact [esi];
extern unsigned long exchange_low(volatile ExtendedValue *, unsigned long);
#pragma aux exchange_low = "xchg [ebx],eax" parm [ebx] [eax] value [eax] modify exact [];
extern unsigned long exchange_high(volatile ExtendedValue *, unsigned long);
#pragma aux exchange_high = "xchg [ebx+4],eax" parm [ebx] [eax] value [eax] modify exact [];
extern unsigned short exchange_exponent(volatile ExtendedValue *, unsigned short);
#pragma aux exchange_exponent = "xchg [ebx+8],ax" parm [ebx] [ax] value [ax] modify exact [];

#pragma aux fxch_sti "x87_target_fxch_sti_" parm [edi] [esi] aborts modify exact [eax ebx esi];
void fxch_sti(unsigned top, unsigned peer)
{
    volatile ExtendedValue *dst = x87_output(X87_SLOT(top));
    volatile ExtendedValue *src = x87_input(peer);
    src->low = exchange_low(dst, src->low);
    src->high = exchange_high(dst, src->high);
    src->exponent = exchange_exponent(dst, src->exponent);
    decode_next();
}

/* The two double-pop forms have distinct entries. Preserve the first
 * operand in the frame before popping it. The flags helper pops the
 * second operand after the comparison. */
#define SCRATCH(frame) (*(volatile ExtendedValue *)(frame)->scratch)
#define COMPARE_POP_TWICE(top) do { \
    EmulatorFrame *frame; \
    RegisterWord part; \
    unsigned short exp; \
    part = x87_left(X87_VALUE(top).low); \
    x87_ds(); \
    frame = value_frame(part); \
    SCRATCH(frame).low = register_part(); \
    part = x87_left(X87_VALUE(top).high); \
    x87_ds(); \
    frame = value_frame(part); \
    SCRATCH(frame).high = register_part(); \
    exp = x87_word(X87_VALUE(top).exponent); \
    x87_ds(); \
    frame = exponent_frame(exp); \
    SCRATCH(frame).exponent = register_exponent(); \
    X87_POP(top); \
    part = x87_left(X87_TEMP); \
    update_flags_pop_from_c(compare_extended_from_c(part, X87_SLOT(x87_top_slot(top)))); \
} while (0)

#pragma aux fucompp "x87_target_fucompp_" parm [edi] aborts modify exact [eax ebx edx edi];
void fucompp(unsigned top)
{
    COMPARE_POP_TWICE(top);
}

#pragma aux fcompp "x87_target_fcompp_" parm [edi] aborts modify exact [eax ebx edx edi];
void fcompp(unsigned top)
{
    COMPARE_POP_TWICE(top);
}
