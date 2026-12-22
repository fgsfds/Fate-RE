/* Additional register forms of the software x87 D9 operations. EDI is a byte offset
 * into the eight saved extended registers. The emulated stack wraps in
 * both directions through the decoder's slot table. Compile with /zm
 * to prevent folding the common tails of the constants and rotations.
 * Sign changes and the single-operand calls live in fpu_register_handlers.c. */
#include "emupop.h"

#pragma pack(push, 1)
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedValue;
#pragma pack(pop)

extern const ExtendedValue x87_positive_zero;
extern const unsigned char x87_status_high_bytes[12];
extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts modify exact [];
extern void update_flags(void);
#pragma aux update_flags "update_flags" aborts modify exact [];
extern void compare_extended(RegisterWord, RegisterWord);
#pragma aux compare_extended "compare_extended" parm [eax] [edx] modify exact [eax ebx ecx edx];
extern void log2_multiply(RegisterWord, RegisterWord);
#pragma aux log2_multiply "log2_multiply" parm [eax] [edx] modify exact [eax ebx ecx edx];
extern void log1p_multiply(RegisterWord, RegisterWord);
#pragma aux log1p_multiply "log1p_multiply" parm [eax] [edx] modify exact [eax ebx ecx edx];
extern void tangent(RegisterWord);
#pragma aux tangent "tangent" parm [eax] modify exact [eax ebx ecx edx];
extern void sine(RegisterWord);
#pragma aux sine "sine" parm [eax] modify exact [eax ebx ecx edx];
extern void cosine(RegisterWord);
#pragma aux cosine "cosine" parm [eax] modify exact [eax ebx ecx edx];
extern unsigned partial_remainder(RegisterWord, RegisterWord);
#pragma aux partial_remainder "partial_remainder" parm [eax] [edx] value [eax] modify exact [eax ebx ecx edx];

extern volatile ExtendedValue *x87_output(RegisterWord);
#pragma aux x87_output = "" parm [esi] value [esi] modify exact [];
extern volatile ExtendedValue *x87_save_slot(RegisterWord);
#pragma aux x87_save_slot = "" parm [ebx] value [ebx] modify exact [];
/* The original clears EAX with the register-destination form of SUB. */
extern unsigned long clear_low(void);
#pragma aux clear_low = "db 2bh,0c0h" value [eax] modify exact [eax];
extern unsigned current_top(void);
#pragma aux current_top = "" value [edi] modify exact [];
extern unsigned short low_word(void);
#pragma aux low_word = "" value [ax] modify exact [];
/* Preserve the input across the sine call. The high word of the
 * significand occurs in both of the last two saved dwords. */
extern void save_argument(volatile ExtendedValue *);
#pragma aux save_argument = "push dword ptr [ebx]" "push dword ptr [ebx+4]" \
    "push dword ptr [ebx+6]" parm [ebx] modify exact [];
extern void restore_argument(volatile ExtendedValue *);
#pragma aux restore_argument = "pop dword ptr [ebx+6]" "pop dword ptr [ebx+4]" \
    "pop dword ptr [ebx]" parm [ebx] modify exact [];

#define X87_ROTATE(top, direction) do { \
    unsigned short mask; \
    x87_cs(); \
    (top) = X87_BITS(&x87_state_slots[0].direction, (top)); \
    x87_cs(); \
    mask = x87_bits(X87_BITS(&x87_state_slots[0].top_bits, (top))); \
    x87_clear_top(); \
    x87_ds(); \
    X87_STATUS |= mask; \
} while (0)

#define X87_RESERVE(top) do { \
    unsigned short clear; \
    X87_ROTATE(top, previous); \
    x87_cs(); \
    clear = x87_bits(X87_BITS(&x87_tag_masks[0][0], (top))); \
    x87_ds(); \
    X87_TAGS &= clear; \
} while (0)

#define STORE_ONE(slot) do { \
    volatile ExtendedValue *result = x87_output(X87_SLOT(slot)); \
    result->low = clear_low(); \
    result->high = 0x80000000UL; \
    result->exponent = 0x3fff; \
} while (0)

#pragma aux ftst "x87_target_ftst_" parm [edi] aborts modify exact [eax ebx ecx edx];
void ftst(unsigned top)
{
    unsigned long part;
    unsigned short exp;
    RegisterWord left;
#define SCRATCH (*(volatile ExtendedValue *)X87_TEMP)
    x87_cs();
    part = x87_left(x87_positive_zero.low);
    x87_ds();
    SCRATCH.low = part;
    x87_cs();
    part = x87_left(x87_positive_zero.high);
    x87_ds();
    SCRATCH.high = part;
    x87_cs();
    exp = x87_word(x87_positive_zero.exponent);
    x87_ds();
    SCRATCH.exponent = exp;
#undef SCRATCH
    left = x87_left(X87_SLOT(top));
    compare_extended(left, X87_TEMP);
    update_flags();
}

#pragma aux fld1 "x87_target_fld1_" parm [edi] aborts modify exact [eax ebx esi edi];
void fld1(unsigned top)
{
    X87_RESERVE(top);
    STORE_ONE(top);
    decode_next();
}

#pragma aux fldl2t "x87_target_fldl2t_" parm [edi] aborts modify exact [ebx esi edi];
void fldl2t(unsigned top)
{
    volatile ExtendedValue *result;
    X87_RESERVE(top);
    result = x87_output(X87_SLOT(top));
    result->low = 0xcd1b8afeUL;
    result->high = 0xd49a784bUL;
    result->exponent = 0x4000;
    decode_next();
}

#pragma aux fldl2e "x87_target_fldl2e_" parm [edi] aborts modify exact [ebx esi edi];
void fldl2e(unsigned top)
{
    volatile ExtendedValue *result;
    X87_RESERVE(top);
    result = x87_output(X87_SLOT(top));
    result->low = 0x5c17f0bcUL;
    result->high = 0xb8aa3b29UL;
    result->exponent = 0x3fff;
    decode_next();
}

#pragma aux fldpi "x87_target_fldpi_" parm [edi] aborts modify exact [ebx esi edi];
void fldpi(unsigned top)
{
    volatile ExtendedValue *result;
    X87_RESERVE(top);
    result = x87_output(X87_SLOT(top));
    result->low = 0x2168c235UL;
    result->high = 0xc900daa2UL;
    result->exponent = 0x4000;
    decode_next();
}

#pragma aux fldlg2 "x87_target_fldlg2_" parm [edi] aborts modify exact [ebx esi edi];
void fldlg2(unsigned top)
{
    volatile ExtendedValue *result;
    X87_RESERVE(top);
    result = x87_output(X87_SLOT(top));
    result->low = 0xfbcff799UL;
    result->high = 0x9a209a84UL;
    result->exponent = 0x3ffd;
    decode_next();
}

#pragma aux fldln2 "x87_target_fldln2_" parm [edi] aborts modify exact [ebx esi edi];
void fldln2(unsigned top)
{
    volatile ExtendedValue *result;
    X87_RESERVE(top);
    result = x87_output(X87_SLOT(top));
    result->low = 0xd1cf79acUL;
    result->high = 0xb17217f7UL;
    result->exponent = 0x3ffe;
    decode_next();
}

#pragma aux fldz "x87_target_fldz_" parm [edi] aborts modify exact [eax ebx esi edi];
void fldz(unsigned top)
{
    volatile ExtendedValue *result;
    unsigned long zero;
    unsigned short mask;
    X87_RESERVE(top);
    result = x87_output(X87_SLOT(x87_top_slot(top)));
    zero = clear_low();
    result->low = zero;
    result->high = zero;
    result->exponent = low_word();
    /* The decoder keeps the new offset in EDI through all three stores. */
    top = current_top();
    x87_cs();
    mask = x87_bits(X87_BITS(&x87_tag_masks[0][0], top));
    x87_ds();
    X87_TAGS &= mask;
    x87_cs();
    mask = x87_bits(X87_BITS(&x87_tag_masks[0][1], top));
    x87_ds();
    X87_TAGS |= mask;
    decode_next();
}

#pragma aux fyl2x "x87_target_fyl2x_" parm [edi] aborts modify exact [eax ebx ecx edx edi];
void fyl2x(unsigned top)
{
    RegisterWord x = x87_left(X87_SLOT(top));
    X87_POP(top);
    log2_multiply(x, X87_SLOT(top));
    x87_continue();
}

#pragma aux fptan "x87_target_fptan_" parm [edi] aborts modify exact [eax ebx ecx edx esi edi];
void fptan(unsigned top)
{
    tangent(x87_left(X87_SLOT(top)));
    X87_RESERVE(top);
    STORE_ONE(top);
    decode_next();
}

#pragma aux fdecstp "x87_target_fdecstp_" parm [edi] aborts modify exact [ebx edi];
void fdecstp(unsigned top)
{
    X87_ROTATE(top, previous);
    decode_next();
}

#pragma aux fincstp "x87_target_fincstp_" parm [edi] aborts modify exact [ebx edi];
void fincstp(unsigned top)
{
    X87_ROTATE(top, next);
    decode_next();
}

/* Keep the word AND. A C mask on just the upper byte generates AND DH.
 * The quotient selects the C0, C1 and C3 bits in the last eight rows. */
extern unsigned short clear_quotient(unsigned short);
#pragma aux clear_quotient = "and dx,0b8ffh" parm [dx] value [dx] modify exact [dx];
extern unsigned char status_high(void);
#pragma aux status_high = "" value [dh] modify exact [];
extern unsigned short status_word(void);
#pragma aux status_word = "" value [dx] modify exact [];
extern unsigned char keep_dh(unsigned char);
#pragma aux keep_dh = "" parm [dh] value [dh] modify exact [];

#pragma aux fprem "x87_target_fprem_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx];
void fprem(unsigned top, unsigned peer)
{
    RegisterWord left = x87_left(X87_SLOT(top));
    unsigned quotient = x87_left(partial_remainder(left, X87_SLOT(peer)) & 7);
    x87_ds();
    clear_quotient(X87_STATUS);
    x87_cs();
    keep_dh(status_high() | x87_status_high_bytes[4 + quotient]);
    x87_ds();
    X87_STATUS = status_word();
    x87_continue();
}

#pragma aux fyl2xp1 "x87_target_fyl2xp1_" parm [edi] aborts modify exact [eax ebx ecx edx edi];
void fyl2xp1(unsigned top)
{
    RegisterWord x = x87_left(X87_SLOT(top));
    X87_POP(top);
    log1p_multiply(x, X87_SLOT(top));
    x87_continue();
}

#pragma aux fsincos "x87_target_fsincos_" parm [edi] aborts modify exact [eax ebx ecx edx edi];
void fsincos(unsigned top)
{
    save_argument(x87_save_slot(X87_SLOT(x87_top_slot(top))));
    sine(x87_left(X87_SLOT(current_top())));
    top = current_top();
    X87_RESERVE(top);
    restore_argument(x87_save_slot(X87_SLOT(x87_top_slot(top))));
    cosine(x87_left(X87_SLOT(current_top())));
    decode_next();
}
