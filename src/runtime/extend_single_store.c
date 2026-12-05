typedef struct {
    unsigned long low;
    unsigned long high;
    unsigned short exponent;
} ExtendedValue;

void store_extended_value(volatile ExtendedValue *destination,
                          unsigned long low, unsigned long high,
                          unsigned long exponent);
#pragma aux store_extended_value "store_extended_value" parm [ebx] [edx] [eax] [ecx] modify exact [];

void store_extended_value(volatile ExtendedValue *destination,
                          unsigned long low, unsigned long high,
                          unsigned long exponent)
{
    destination->low = low;
    destination->high = high;
    destination->exponent = exponent;
}

void store_extended_value_ecx(volatile ExtendedValue *destination,
                              unsigned long low, unsigned long high,
                              unsigned long exponent);
#pragma aux store_extended_value_ecx "store_extended_value_ecx" parm [ecx] [eax] [edx] [esi] modify exact [];

void store_extended_value_ecx(volatile ExtendedValue *destination,
                              unsigned long low, unsigned long high,
                              unsigned long exponent)
{
    destination->low = low;
    destination->high = high;
    destination->exponent = exponent;
}
