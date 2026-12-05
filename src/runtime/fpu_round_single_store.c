void round_single_store(volatile unsigned long *, unsigned long);
#pragma aux round_single_store "round_single_store" parm [ebx] [edx] modify exact [];
void round_single_store(volatile unsigned long *significand, unsigned long mask)
{
    significand[1] &= mask;
    significand[0] = 0;
}
