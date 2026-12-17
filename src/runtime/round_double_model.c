/* Round an extended significand to the emulator's double-precision boundary. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} Number;

void round_double_model(volatile Number *);
#pragma aux round_double_model parm [ebx] modify exact [eax ecx edx];
void round_double_model(volatile Number *number)
{
    unsigned long mask = 0xfffff800UL, low = number->low;
    if (low & 0x400UL) {
        if (!(low & 0x3ffUL))
            mask <<= 1;
        number->low += 0x800UL;
        if (number->low < low) {
            ++number->high;
            if (!number->high) {
                number->high = 0x80000000UL;
                ++number->exponent;
            }
        }
    }
    number->low &= mask;
}
