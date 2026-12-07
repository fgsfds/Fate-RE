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

extern void store_d9_l2t(volatile ExtendedValue *destination);
#pragma aux store_d9_l2t parm routine [esi] modify exact [];
void store_d9_l2t(volatile ExtendedValue *destination)
{
    destination->low = 0xcd1b8afeUL;
    destination->high = 0xd49a784bUL;
    destination->exponent = 0x4000U;
}

extern void store_d9_l2e(volatile ExtendedValue *destination);
#pragma aux store_d9_l2e parm routine [esi] modify exact [];
void store_d9_l2e(volatile ExtendedValue *destination)
{
    destination->low = 0x5c17f0bcUL;
    destination->high = 0xb8aa3b29UL;
    destination->exponent = 0x3fffU;
}

extern void store_d9_lg2(volatile ExtendedValue *destination);
#pragma aux store_d9_lg2 parm routine [esi] modify exact [];
void store_d9_lg2(volatile ExtendedValue *destination)
{
    destination->low = 0xfbcff799UL;
    destination->high = 0x9a209a84UL;
    destination->exponent = 0x3ffdU;
}

extern void store_d9_ln2(volatile ExtendedValue *destination);
#pragma aux store_d9_ln2 parm routine [esi] modify exact [];
void store_d9_ln2(volatile ExtendedValue *destination)
{
    destination->low = 0xd1cf79acUL;
    destination->high = 0xb17217f7UL;
    destination->exponent = 0x3ffeU;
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
