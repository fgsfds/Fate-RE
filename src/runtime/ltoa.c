/* Stack reversal and signed wrapper adapted from Deer-RE b37dde6e.
 * This version leaves the division and both copies to the compiler. */
#include "rtdigits.h"

/* Keep EDI available to the caller throughout the conversion. Watcom
 * saves the return pointer on the stack and holds the radix in EBP.
 * The first cursor still comes directly from the incoming EDX. */
extern unsigned saved_edi(void);
#pragma aux saved_edi = value [edi] modify exact [];
extern void keep_edi(unsigned);
#pragma aux keep_edi = parm [edi] modify exact [];
extern char *output_in_edx(void);
#pragma aux output_in_edx = value [edx] modify exact [];
extern unsigned remainder_in_edx(unsigned);
#pragma aux remainder_in_edx = parm [edx] value [edx] modify exact [];

char *ultoa(unsigned long value, char *volatile out, int radix)
{
    unsigned saved = saved_edi();
    char reversed[34];
    char *cursor = output_in_edx();
    char *p = reversed + 1;
    unsigned digit;

    reversed[0] = 0;
    do {
        unsigned *slot;
        digit = (unsigned)radix;
        slot = divisor_slot(&digit, value);
        *slot = remainder_in_edx(value_in_eax() % *slot);
        value = value_in_eax();
        *p++ = Alphabet[digit];
    } while (value);
    do {
        *cursor++ = *--p;
    } while (*p);
    keep_edi(saved);
    return out;
}

char *ltoa(long value, char *out, int radix)
{
    char *start = out;

    if (radix == 10 && value < 0) {
        value = (long)(0u - (unsigned long)value);
        *out++ = '-';
    }
    ultoa((unsigned long)value, out, radix);
    return start;
}
