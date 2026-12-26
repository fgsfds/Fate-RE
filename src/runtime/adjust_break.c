/* Small-model sbrk and __brk. Adapted from Deer-RE e82f4c09
   (sbrk386.c and rtbreak.h), which drew on Fate-RE 58b153fb.
   This member uses byte comparisons and a shared return sequence. */
#include "rtbreak.h"

extern unsigned _STACKTOP;
extern int *__get_errno_ptr(void);

enum { ENOMEM = 5, EINVAL = 9 };

extern int increment_in_ecx(int);
#pragma aux increment_in_ecx = parm [ecx] value [ecx] modify exact [];

extern int high_in_eax(int);
#pragma aux high_in_eax = parm [eax] value [eax] modify exact [];

unsigned sbrk(int increment)
{
    unsigned result;

    increment = increment_in_ecx(increment);
    if (SEPARATE) {
        if (increment > 0) {
            increment = (int)(increment + 4095U) & ~4095;
            if (_Extender == 1) {
                /* Keep the rounded count in ECX while EAX supplies
                   the high half for the BX:CX service argument. */
                increment = increment_in_ecx(increment);
                result = (unsigned)dpmi_alloc(high_in_eax(increment >> 16),
                                              increment_in_ecx(increment));
            } else {
                result = builder_alloc(size_in_ebx(increment), 0x80004800U);
            }
            if (result)
                return result;
            *__get_errno_ptr() = ENOMEM;
        } else {
            *__get_errno_ptr() = EINVAL;
        }
        return ~0U;
    }
    if (PHARLAP)
        _curbrk = ds_limit() + 1;
    return __brk(_curbrk + increment);
}

/* The high bit is the query status. Only DI is a selector.
   Pass it in ES after the sign test, without disturbing EDI. */
extern unsigned short segment_of(int);
#pragma aux segment_of = parm [edi] value [di] modify exact [];
extern int query_selector(unsigned);
#pragma aux query_selector = "mov ah,0edh" "int 21h" "shl eax,31" "and edi,0ffffh" \
    "or edi,eax" parm [ebx] value [edi] modify exact [eax ebx ecx edx esi edi];
extern unsigned short data_selector(void);
#pragma aux data_selector = "db 8ch,0d8h" value [ax] modify exact [eax];
extern int change_limit(unsigned, unsigned short);
#pragma aux change_limit = "mov ah,4ah" "int 21h" "rcl eax,1" "ror eax,1" parm [ebx] [es] \
    value [eax] modify exact [eax ebx ecx edx esi edi es];

unsigned __brk(unsigned next)
{
    unsigned size, old;
    int selector;

    if (next < _STACKTOP) {
        *__get_errno_ptr() = ENOMEM;
        return ~0U;
    }

    /* OS/386 resizes the parent selector and DS in paragraphs.
     * Other extenders use pages except the Rational subtype that
     * expects a paragraph count. */
    if (!_Extender) {
        size = (next + 15) >> 4;
        if (!size)
            size = 0xfffffff;
        selector = query_selector(data_selector());
        if (selector < 0 && change_limit(size, segment_of(selector)) < 0) {
            *__get_errno_ptr() = ENOMEM;
            return ~0U;
        }
        if (change_limit(size, data_selector()) < 0) {
            *__get_errno_ptr() = ENOMEM;
            return ~0U;
        }
    } else {
        size = (next + 4095) >> 12;
        if (!size)
            size = 0xfffff;
        if (_Extender == 1 && _ExtenderSubtype == 1)
            size <<= 8;
        if (change_limit(size, data_selector()) < 0) {
            *__get_errno_ptr() = ENOMEM;
            return ~0U;
        }
    }
    old = _curbrk;
    _curbrk = next;
    return old;
}
