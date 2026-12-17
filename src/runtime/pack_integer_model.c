/* Pack the extended significand after the rounding step. The original
 * entries return the integer-indefinite bit pattern on overflow. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedInteger;

unsigned long pack_signed_model(const ExtendedInteger *number);
#pragma aux pack_signed_model parm [eax] value [eax] modify exact [eax];
unsigned long pack_signed_model(const ExtendedInteger *number)
{
    unsigned short exponent = number->exponent;
    int bits = (exponent & 0x7fff) - 0x3ffe;
    unsigned long magnitude;
    if (bits <= 0)
        return 0;
    if (bits > 31)
        return 0x80000000UL;
    magnitude = number->high >> (32 - bits);
    return exponent & 0x8000 ? 0UL - magnitude : magnitude;
}

unsigned long pack_unsigned_model(const ExtendedInteger *number);
#pragma aux pack_unsigned_model parm [eax] value [eax] modify exact [eax];
unsigned long pack_unsigned_model(const ExtendedInteger *number)
{
    unsigned short exponent = number->exponent;
    int bits = (exponent & 0x7fff) - 0x3ffe;
    unsigned long magnitude;
    if (bits <= 0)
        return 0;
    if (bits > 32)
        return 0x80000000UL;
    magnitude = bits == 32 ? number->high : number->high >> (32 - bits);
    return exponent & 0x8000 ? 0UL - magnitude : magnitude;
}

