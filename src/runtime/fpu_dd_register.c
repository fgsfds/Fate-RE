/* DD register forms. A store marks its destination valid, even when it
 * aliases ST(0). The pop in FSTP happens after the copy and tag update. */
#include "emureg.h"

#define CLEAR_TAG(peer) do { \
    unsigned short mask; \
    x87_cs(); \
    mask = x87_bits(X87_BITS(&x87_tag_masks[0][0], (peer))); \
    x87_ds(); \
    ((unsigned short *)register_frame())[4] &= mask; \
} while (0)

#pragma aux ffree_sti "x87_target_ffree_sti_" parm [esi] aborts modify exact [ebx];
void ffree_sti(unsigned peer)
{
    unsigned short mask;
    CLEAR_TAG(peer);
    x87_cs();
    mask = x87_bits(X87_BITS(&x87_tag_masks[0][4], peer));
    x87_ds();
    X87_TAGS |= mask;
    decode_next();
}

#define STORE_TOP(top, peer) do { \
    X87_COPY_SLOT(peer, top); \
    (peer) = x87_source_slot(peer); \
    CLEAR_TAG(peer); \
} while (0)

#pragma aux fst_sti "x87_target_fst_sti_" parm [edi] [esi] aborts modify exact [eax ebx];
void fst_sti(unsigned top, unsigned peer)
{
    STORE_TOP(top, peer);
    decode_next();
}

#pragma aux fucom_sti "x87_target_fucom_sti_" parm [edi] [esi] aborts modify exact [eax edx];
void fucom_sti(unsigned top, unsigned peer)
{
    RegisterWord left = x87_left(X87_SLOT(top));
    RegisterWord right = X87_SLOT(x87_source_slot(peer));
    RegisterWord condition = compare_extended_from_c(left, right);
    update_flags_from_c(condition);
}

#pragma aux fucomp_sti "x87_target_fucomp_sti_" parm [edi] [esi] aborts modify exact [eax edx];
void fucomp_sti(unsigned top, unsigned peer)
{
    RegisterWord left = x87_left(X87_SLOT(top));
    RegisterWord right = X87_SLOT(x87_source_slot(peer));
    RegisterWord condition = compare_extended_from_c(left, right);
    update_flags_pop_from_c(condition);
}

#pragma aux fstp_sti "x87_target_fstp_sti_" parm [edi] [esi] aborts modify exact [eax ebx];
void fstp_sti(unsigned top, unsigned peer)
{
    STORE_TOP(top, peer);
    mark_empty_and_pop();
}
