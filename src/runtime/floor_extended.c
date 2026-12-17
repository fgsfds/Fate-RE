/* Convert the runtime's extended significand to a signed 32-bit floor.
 * The result is returned as its two's-complement bit pattern.
 */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedNumber;

unsigned long floor_extended(const ExtendedNumber *);
#pragma aux floor_extended parm [eax] value [eax] modify exact [eax];
unsigned long floor_extended(const ExtendedNumber *number)
{
    unsigned short sign_exponent = number->exponent;
    unsigned short exponent = sign_exponent & 0x7fff;
    unsigned shift;
    unsigned long magnitude, remainder, high;

    if (exponent == 0) return 0;
    if (exponent <= 0x3ffe)
        return (sign_exponent & 0x8000) ? ~0UL : 0;
    shift = exponent - 0x3ffe;
    if (shift > 31) return 0x80000000UL;
    high = number->high;
    magnitude = high >> (32 - shift);
    remainder = number->low | (high << shift);
    if (sign_exponent & 0x8000)
        return 0UL - (magnitude + (remainder != 0));
    return magnitude;
}
