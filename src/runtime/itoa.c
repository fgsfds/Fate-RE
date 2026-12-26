/* Stack reversal and signed wrapper adapted from Deer-RE b37dde6e.
 * This version leaves the division and both copies to the compiler. */
#include "rtdigits.h"

char *utoa(unsigned int value, char *out, int radix)
{
    char reversed[34];
    char *cursor = out;
    char *p = reversed + 1;
    unsigned digit;

    reversed[0] = 0;
    do {
        unsigned *slot;
        unsigned rem;
        digit = (unsigned)radix;
        slot = divisor_slot(&digit, value);
        rem = value_in_eax() % *slot;
        *slot = value_in_eax();
        *p++ = Alphabet[rem];
        value = digit;
    } while (value);
    do {
        *cursor++ = *--p;
    } while (*p);
    return out;
}

char *itoa(int value, char *out, int radix)
{
    char *start = out;

    if (radix == 10 && value < 0) {
        value = (int)(0u - (unsigned int)value);
        *out++ = '-';
    }
    utoa((unsigned int)value, out, radix);
    return start;
}
