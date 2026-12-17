/* Expand binary64 into the emulator's ten-byte extended format.
 * The return value requests the invalid-operation notification for NaNs.
 * The caller delivers that notification before publishing the result. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedNumber;

unsigned extend_double_model(unsigned long, unsigned long, ExtendedNumber *);
#pragma aux extend_double_model parm [eax] [edx] [ebx] value [eax] modify exact [eax ecx edx];
unsigned extend_double_model(unsigned long low, unsigned long high, ExtendedNumber *out)
{
    unsigned short sign = (unsigned short)((high >> 16) & 0x8000);
    unsigned short exponent = (unsigned short)((high >> 20) & 0x7ff);
    unsigned long upper = (high << 11) | (low >> 21);
    unsigned long lower = low << 11;
    unsigned invalid = 0;

    if (exponent == 0x7ff) {
        exponent = 0x7fff;
        if ((high & 0xfffffUL) || low) {
            upper |= 0x40000000UL;
            invalid = 1;
        }
        upper |= 0x80000000UL;
    } else if (exponent) {
        exponent += 0x3c00;
        upper |= 0x80000000UL;
    } else if (upper || lower) {
        exponent = 0x3c01;
        while (!(upper & 0x80000000UL)) {
            upper = (upper << 1) | (lower >> 31);
            lower <<= 1;
            --exponent;
        }
    } else {
        /* The original clears the sign when expanding either zero. */
        sign = 0;
    }
    out->low = lower;
    out->high = upper;
    out->exponent = exponent | sign;
    return invalid;
}
