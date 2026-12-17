/* Read fields of an extended-precision value in the emulator's register ABI. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedNumber;

unsigned short extended_exponent(const ExtendedNumber *);
#pragma aux extended_exponent parm [eax] value [cx] modify exact [cx];
unsigned short extended_exponent(const ExtendedNumber *number)
{
    return number->exponent;
}

unsigned long extended_high(const ExtendedNumber *);
#pragma aux extended_high parm [eax] value [edx] modify exact [edx];
unsigned long extended_high(const ExtendedNumber *number)
{
    return number->high;
}

unsigned long extended_low(const ExtendedNumber *);
#pragma aux extended_low parm [eax] value [ebx] modify exact [ebx];
unsigned long extended_low(const ExtendedNumber *number)
{
    return number->low;
}

unsigned long extended_low_eax(const ExtendedNumber *);
#pragma aux extended_low_eax parm [eax] value [eax] modify exact [eax];
unsigned long extended_low_eax(const ExtendedNumber *number)
{
    return number->low;
}

unsigned short extended_exponent_si(const ExtendedNumber *);
#pragma aux extended_exponent_si parm [eax] value [si] modify exact [si];
unsigned short extended_exponent_si(const ExtendedNumber *number)
{
    return number->exponent;
}
