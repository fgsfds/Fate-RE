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

extern void store_extended_value_edi(volatile ExtendedValue *destination,
                                     unsigned long low, unsigned long high,
                                     unsigned long exponent);
#pragma aux store_extended_value_edi parm [edi] [eax] [edx] [esi] modify exact [];
void store_extended_value_edi(volatile ExtendedValue *destination,
                              unsigned long low, unsigned long high,
                              unsigned long exponent)
{
    destination->low = low;
    destination->high = high;
    destination->exponent = (unsigned short)exponent;
}

extern void store_extended_value_ebx_esi(volatile ExtendedValue *destination,
                                         unsigned long low, unsigned long high,
                                         unsigned long exponent);
#pragma aux store_extended_value_ebx_esi parm [ebx] [eax] [edx] [esi] modify exact [];
void store_extended_value_ebx_esi(volatile ExtendedValue *destination,
                                  unsigned long low, unsigned long high,
                                  unsigned long exponent)
{
    destination->low = low;
    destination->high = high;
    destination->exponent = (unsigned short)exponent;
}

extern void store_extended_value_ebx_ecx(volatile ExtendedValue *destination,
                                         unsigned long low, unsigned long high,
                                         unsigned long exponent);
#pragma aux store_extended_value_ebx_ecx parm [ebx] [eax] [edx] [ecx] modify exact [];
void store_extended_value_ebx_ecx(volatile ExtendedValue *destination,
                                  unsigned long low, unsigned long high,
                                  unsigned long exponent)
{
    destination->low = low;
    destination->high = high;
    destination->exponent = (unsigned short)exponent;
}

extern void store_extended_value_edi_ebx(volatile ExtendedValue *destination,
                                         unsigned long low, unsigned long high,
                                         unsigned long exponent);
#pragma aux store_extended_value_edi_ebx parm [edi] [eax] [edx] [ebx] modify exact [];
void store_extended_value_edi_ebx(volatile ExtendedValue *destination,
                                  unsigned long low, unsigned long high,
                                  unsigned long exponent)
{
    destination->low = low;
    destination->high = high;
    destination->exponent = (unsigned short)exponent;
}

extern void store_extended_value_esi_eax(volatile ExtendedValue *destination,
                                         unsigned long value);
#pragma aux store_extended_value_esi_eax parm [esi] [eax] modify exact [];
void store_extended_value_esi_eax(volatile ExtendedValue *destination,
                                  unsigned long value)
{
    destination->low = value;
    destination->high = value;
    destination->exponent = (unsigned short)value;
}

extern void store_extended_value_eax_edx(volatile ExtendedValue *destination,
                                         unsigned long value);
#pragma aux store_extended_value_eax_edx parm [eax] [edx] modify exact [];
void store_extended_value_eax_edx(volatile ExtendedValue *destination,
                                  unsigned long value)
{
    destination->low = value;
    destination->high = value;
    destination->exponent = (unsigned short)value;
}
