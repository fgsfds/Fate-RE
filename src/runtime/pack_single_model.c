/* Convert an extended significand to the emulator's binary32 representation.
 * The original flushes underflow to zero and rounds halfway values to even. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedSingle;

unsigned long pack_single_model(const ExtendedSingle *number);
#pragma aux pack_single_model parm [eax] value [eax] modify exact [eax];
unsigned long pack_single_model(const ExtendedSingle *number)
{
    unsigned long high = number->high, mask = 0xffffff00UL;
    unsigned short exponent = number->exponent, magnitude;
    unsigned long sign;

    if (high & 0x80UL) {
        if (!(high & 0x7fUL) && !number->low)
            mask = 0xfffffe00UL;
        high += 0x100UL;
        if (high < 0x100UL) {
            high = 0x80000000UL;
            ++exponent;
        }
    }
    high &= mask;
    magnitude = exponent & 0x7fff;
    sign = (unsigned long)(exponent & 0x8000) << 16;
    if (!magnitude)
        return high;
    if (magnitude == 0x7fff)
        return sign | 0x7f800000UL | ((high >> 8) & 0x7fffffUL);
    if (magnitude < 0x3f80)
        return 0;
    magnitude -= 0x3f80;
    if (magnitude >= 255)
        return sign | 0x7f800000UL;
    return sign | ((unsigned long)magnitude << 23) | ((high >> 8) & 0x7fffffUL);
}
