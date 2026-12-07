typedef struct {
    unsigned long low;
    unsigned long high;
    unsigned short exponent;
} ExtendedValue;

extern void store_d9_pi(volatile ExtendedValue *destination);
#pragma aux store_d9_pi parm routine [esi] modify exact [];

void store_d9_pi(volatile ExtendedValue *destination)
{
    destination->low = 0x2168c235UL;
    destination->high = 0xc900daa2UL;
    destination->exponent = 0x4000U;
}

extern void store_d9_unity(volatile ExtendedValue *destination,
                           unsigned long low);
#pragma aux store_d9_unity parm routine [esi] [eax] modify exact [];
void store_d9_unity(volatile ExtendedValue *destination, unsigned long low)
{
    destination->low = low;
    destination->high = 0x80000000UL;
    destination->exponent = 0x3fffU;
}
