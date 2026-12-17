/* Model the historical single-to-double bit conversion, including its
 * non-IEEE handling of negative zero and small subnormals.
 * This research model is not linked into the executable.
 */
void widen_model(unsigned long, unsigned long *, unsigned long *);
#pragma aux widen_model parm [eax] [edx] [ecx] modify exact [eax ebx ecx edx esi edi];
void widen_model(unsigned long bits, unsigned long *low, unsigned long *high)
{
    unsigned long magnitude = bits & 0x7fffffffUL;
    unsigned long sign = bits & 0x80000000UL;
    unsigned long adjusted, packed;
    unsigned shifts = 0;

    if (!magnitude) {
        *low = bits;
        *high = 0;
        return;
    }
    if (magnitude == 0x7f800000UL) {
        *low = 0;
        *high = bits | 0x7ff00000UL;
        return;
    }
    adjusted = magnitude;
    if (!(magnitude & 0x7f800000UL)) {
        do {
            adjusted <<= 1;
            ++shifts;
        } while (!(adjusted & 0x00800000UL));
        adjusted -= (unsigned long)shifts << 23;
    }
    packed = ((adjusted >> 3) | ((adjusted & 0x80000000UL) ? 0xe0000000UL : 0))
             & 0x7fffffffUL;
    packed |= sign;
    *low = (adjusted & 7UL) << 29;
    *high = packed + 0x38000000UL;
}
