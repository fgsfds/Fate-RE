void round_single_store(volatile unsigned long *, unsigned long);
#pragma aux round_single_store "round_single_store" parm [ebx] [edx] modify exact [];
void round_single_store(volatile unsigned long *significand, unsigned long mask)
{
    significand[1] &= mask;
    significand[0] = 0;
}

typedef struct {
    unsigned long low;
    unsigned long high;
    unsigned short exponent;
} RoundDoubleSignificand;

void round_double_overflow_mask(volatile RoundDoubleSignificand *significand,
                                unsigned long mask);
#pragma aux round_double_overflow_mask "round_double_overflow_mask" parm [ebx] [edx] modify exact [];
void round_double_overflow_mask(volatile RoundDoubleSignificand *significand,
                                unsigned long mask)
{
    significand->high = 0x80000000UL;
    ++significand->exponent;
    significand->low &= mask;
}
