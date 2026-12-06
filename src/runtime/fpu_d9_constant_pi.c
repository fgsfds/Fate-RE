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
