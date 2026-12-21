/* Stack-pop counterpart of X87_PUSH. The code tables share one layout. */
#ifndef EMUPOP_H
#define EMUPOP_H

#include "emupush.h"
#include "emutbl.h"

/* Empty ST(0) after using it. The caller expects the next register
 * offset in EDI and the corresponding TOP bits in the status word. */
#define X87_POP(top) do { \
    unsigned short mask; \
    x87_cs(); \
    mask = x87_bits(X87_BITS(&x87_tag_masks[0][0], (top))); \
    x87_ds(); \
    X87_TAGS &= mask; \
    x87_cs(); \
    mask = x87_bits(X87_BITS(&x87_tag_masks[0][4], (top))); \
    x87_ds(); \
    X87_TAGS |= mask; \
    x87_cs(); \
    (top) = X87_BITS(&x87_state_slots[0].next, (top)); \
    x87_cs(); \
    mask = x87_bits(X87_BITS(&x87_state_slots[0].top_bits, (top))); \
    x87_clear_top(); \
    x87_ds(); \
    X87_STATUS |= mask; \
} while (0)

#endif
