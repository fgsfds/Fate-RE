/* Register operations in the software x87 decoder. Slot numbers are byte
 * offsets, including when the two operands refer to the same slot. */
#ifndef EMUREG_H
#define EMUREG_H

#include "emupop.h"

#pragma pack(push, 1)
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedValue;
#pragma pack(pop)
typedef char extended_value_size[sizeof(ExtendedValue) == 10 ? 1 : -1];

/* Each transfer reads one field into EAX (AX for the exponent) and then
 * stores it using EBP and the destination index. The empty bindings keep
 * those registers live without adding a copy of EBP. The ordinary modify
 * clause on a frame result lets Watcom account for the return register. */
extern EmulatorFrame *register_frame(void);
#pragma aux register_frame = "" value [ebp] modify [];
extern EmulatorFrame *value_frame(RegisterWord);
#pragma aux value_frame = "" parm [eax] value [ebp] modify [];
extern EmulatorFrame *exponent_frame(unsigned short);
#pragma aux exponent_frame = "" parm [ax] value [ebp] modify [];
extern RegisterWord register_part(void);
#pragma aux register_part = "" value [eax] modify exact [];
extern unsigned short register_exponent(void);
#pragma aux register_exponent = "" value [ax] modify exact [];

#define X87_FIELD_AT(frame, slot) \
    (*(volatile ExtendedValue *)((char *)(frame)->slots + (slot)))
#define X87_VALUE(slot) X87_FIELD_AT(register_frame(), slot)
#define X87_COPY_SLOT(dest, source) do { \
    EmulatorFrame *frame; \
    frame = value_frame(X87_VALUE(source).low); \
    X87_FIELD_AT(frame, dest).low = register_part(); \
    frame = value_frame(X87_VALUE(source).high); \
    X87_FIELD_AT(frame, dest).high = register_part(); \
    frame = exponent_frame(X87_VALUE(source).exponent); \
    X87_FIELD_AT(frame, dest).exponent = register_exponent(); \
} while (0)

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts modify exact [];
extern void mark_empty_and_pop(void);
#pragma aux mark_empty_and_pop "mark_empty_and_pop" aborts modify exact [];

extern RegisterWord compare_extended_from_c(RegisterWord left, RegisterWord right);
#pragma aux compare_extended_from_c "compare_extended" parm [eax] [edx] value [eax] modify exact [eax edx];
extern void update_flags_from_c(RegisterWord condition);
#pragma aux update_flags_from_c "update_flags" parm [eax] aborts modify exact [];
extern void update_flags_pop_from_c(RegisterWord condition);
#pragma aux update_flags_pop_from_c "update_flags_pop" parm [eax] aborts modify exact [];

#endif
