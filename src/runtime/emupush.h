/* Input and output are byte offsets in the 80-bit register stack. */
#ifndef EMUPUSH_H
#define EMUPUSH_H

#include "emuframe.h"

extern const unsigned short x87_previous_top[], x87_top_bits[], x87_tag_clear[];

/* The tables are in CS. EBP would select SS for the emulator state.
 * Keep the overrides before the compiler's operand-size prefixes. */
extern void x87_cs(void);
#pragma aux x87_cs = "db 2eh" modify exact [];
extern void x87_ds(void);
#pragma aux x87_ds = "db 3eh" modify exact [];
extern unsigned short x87_bits(unsigned short);
#pragma aux x87_bits = "" parm [bx] value [bx] modify exact [];

/* C narrows this to a byte operation on the upper half of the status. */
extern void x87_clear_top(void);
#pragma aux x87_clear_top = "db 3eh" "and word ptr [ebp+4],0c7ffh" modify exact [];

#define X87_BITS(table, slot) \
    (*(const unsigned short *)((const char *)(table) + (slot)))
#define X87_STATUS (((unsigned short *)current_frame())[2])
#define X87_TAGS   (((unsigned short *)current_frame())[4])

/* Reserve the register before converting the new operand. The decoder
 * expects the new TOP in EDI and the selected tag pair cleared. */
#define X87_PUSH(top) do { \
    unsigned short mask; \
    x87_cs(); \
    (top) = X87_BITS(x87_previous_top, (top)); \
    x87_cs(); \
    mask = x87_bits(X87_BITS(x87_top_bits, (top))); \
    x87_clear_top(); \
    x87_ds(); \
    X87_STATUS |= mask; \
    x87_cs(); \
    mask = x87_bits(X87_BITS(x87_tag_clear, (top))); \
    x87_ds(); \
    X87_TAGS &= mask; \
} while (0)

#endif
