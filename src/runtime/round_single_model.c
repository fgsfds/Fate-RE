/* Round an extended significand to single precision in place. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} Number;

void round_model(volatile Number *n);
#pragma aux round_model parm [ebx] modify exact [eax ecx edx];

void round_model(volatile Number *n)
{
    unsigned long mask = 0xffffff00UL, high = n->high;
    if (high & 0x80UL) {
        /* A halfway value rounds to an even retained bit. */
        if (!(high & 0x7fUL) && !n->low)
            mask <<= 1;
        n->high += 0x100UL;
        if (n->high < high) {
            n->high = 0x80000000UL;
            ++n->exponent;
        }
    }
    n->high &= mask;
    n->low = 0;
}
