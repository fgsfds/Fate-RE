/* Expand a binary32 operand using the emulator's original field layout.
 * Exponent-zero inputs retain their bits in the high significand word. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedNumber;

extern void low_word_result(unsigned long);
#pragma aux low_word_result = parm [edx] modify exact [];
unsigned long extend_single_model(unsigned long, ExtendedNumber *);
#pragma aux extend_single_model parm [eax] [edx] value [eax] modify exact [eax edx];
unsigned long extend_single_model(unsigned long bits, ExtendedNumber *out)
{
    unsigned short exponent = (unsigned short)((bits >> 23) & 0xff);
    unsigned short sign = (unsigned short)((bits >> 16) & 0x8000);
    unsigned long high = bits;

    if (exponent) {
        high = bits << 8;
        if (exponent == 0xff) {
            exponent = 0x7fff;
            if (high & 0x7fffffffUL)
                high |= 0x40000000UL;
        } else {
            exponent += 0x3f80;
        }
        high |= 0x80000000UL;
        exponent |= sign;
    }
    out->low = 0;
    out->high = high;
    out->exponent = exponent;
    low_word_result(0);
    return high;
}
