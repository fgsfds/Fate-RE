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

unsigned short extended_exponent_from_edx(const ExtendedNumber *);
#pragma aux extended_exponent_from_edx parm [edx] value [si] modify exact [si];
unsigned short extended_exponent_from_edx(const ExtendedNumber *n) { return n->exponent; }

unsigned long extended_high_from_edx(const ExtendedNumber *);
#pragma aux extended_high_from_edx parm [edx] value [ecx] modify exact [ecx];
unsigned long extended_high_from_edx(const ExtendedNumber *n) { return n->high; }

unsigned long extended_low_from_edx(const ExtendedNumber *);
#pragma aux extended_low_from_edx parm [edx] value [ebx] modify exact [ebx];
unsigned long extended_low_from_edx(const ExtendedNumber *n) { return n->low; }

unsigned short extended_exponent_di_from_edx(const ExtendedNumber *);
#pragma aux extended_exponent_di_from_edx parm [edx] value [di] modify exact [di];
unsigned short extended_exponent_di_from_edx(const ExtendedNumber *n) { return n->exponent; }

unsigned short extended_exponent_from_edi(const ExtendedNumber *);
#pragma aux extended_exponent_from_edi parm [edi] value [si] modify exact [si];
unsigned short extended_exponent_from_edi(const ExtendedNumber *n) { return n->exponent; }

unsigned short extended_exponent_ax_from_edi(const ExtendedNumber *);
#pragma aux extended_exponent_ax_from_edi parm [edi] value [ax] modify exact [ax];
unsigned short extended_exponent_ax_from_edi(const ExtendedNumber *n) { return n->exponent; }

unsigned long extended_high_from_edi(const ExtendedNumber *);
#pragma aux extended_high_from_edi parm [edi] value [ecx] modify exact [ecx];
unsigned long extended_high_from_edi(const ExtendedNumber *n) { return n->high; }

unsigned long extended_low_from_edi(const ExtendedNumber *);
#pragma aux extended_low_from_edi parm [edi] value [ebx] modify exact [ebx];
unsigned long extended_low_from_edi(const ExtendedNumber *n) { return n->low; }
