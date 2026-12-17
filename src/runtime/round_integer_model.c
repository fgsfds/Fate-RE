/* Round an extended significand to an integer using the emulator's control
 * modes. Preserve its original halfway-bit test and normalization behavior. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedInteger;

void round_integer_model(ExtendedInteger *, unsigned);
#pragma aux round_integer_model parm [eax] [edx] modify exact [eax ebx ecx edx];
void round_integer_model(ExtendedInteger *number, unsigned control)
{
    unsigned short exponent = number->exponent;
    unsigned magnitude = exponent & 0x7fff;
    unsigned long low = number->low, high = number->high;
    unsigned long mask, fraction, half, previous;
    unsigned bits, upper_bits, halfway, greater, odd, increment;

    if ((exponent & 0x8000) && (control == 0x400 || control == 0x800))
        control ^= 0xc00;
    if (control == 0xc00)
        control = 0x400;
    if (magnitude >= 0x403f)
        return;
    bits = 0x403e - magnitude;
    if (bits >= 64) {
        if (control == 0x800 ||
            (!control && magnitude == 0x3ffe && (high != 0x80000000UL || low))) {
            number->low = 0;
            number->high = 0x80000000UL;
            number->exponent = (exponent & 0x8000) | 0x3fff;
        } else {
            number->low = number->high = 0;
            number->exponent = 0;
        }
        return;
    }
    if (!bits)
        return;

    if (bits < 32) {
        mask = (1UL << bits) - 1;
        fraction = low & mask;
        half = 1UL << (bits - 1);
        halfway = fraction == half;
        greater = fraction > half;
        odd = bits == 31 ? high & 1 : (low >> (bits + 1)) & 1;
        low &= ~mask;
        increment = control == 0x800 ? fraction != 0 :
                    !control && (greater || (halfway && odd));
        if (increment) {
            previous = low;
            low += 1UL << bits;
            if (low < previous && ++high == 0) {
                high = 0x80000000UL;
                ++exponent;
            }
        }
    } else {
        upper_bits = bits - 32;
        mask = (1UL << upper_bits) - 1;
        fraction = high & mask;
        if (!upper_bits) {
            halfway = low == 0x80000000UL;
            greater = low > 0x80000000UL;
        } else {
            half = 1UL << (upper_bits - 1);
            halfway = fraction == half && !low;
            greater = fraction > half || (fraction == half && low != 0);
        }
        /* The original tests the bit above the retained bit on ties.
         * At the word boundary its rotated low word forces an increment. */
        odd = !upper_bits ? 1 : upper_bits == 31 ? 0 : (high >> (upper_bits + 1)) & 1;
        increment = control == 0x800 ? (fraction != 0 || low) :
                    !control && (greater || (halfway && odd));
        high &= ~mask;
        low = 0;
        if (increment) {
            previous = high;
            high += 1UL << upper_bits;
            if (high < previous) {
                high = 0x80000000UL;
                ++exponent;
            }
        }
    }
    number->low = low;
    number->high = high;
    number->exponent = exponent;
}

/* Shared stores used by the below-one and high-word paths. */
void round_store_one(ExtendedInteger *);
#pragma aux round_store_one parm [edi] modify exact [];
void round_store_one(ExtendedInteger *number)
{
    number->high = 0x80000000UL;
    number->exponent |= 0x3fff;
}

void round_clear_low(ExtendedInteger *);
#pragma aux round_clear_low parm [edi] modify exact [];
void round_clear_low(ExtendedInteger *number)
{
    number->low = 0;
}
