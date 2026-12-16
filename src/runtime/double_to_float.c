/* Narrow the software runtime's binary64 representation to binary32.
   The historical helper flushes small values to positive zero. */
unsigned long double_to_float(unsigned long low, unsigned long high);
#pragma aux double_to_float parm [eax] [edx] value [eax] modify exact [eax edx];

unsigned long double_to_float(unsigned long low, unsigned long high)
{
    unsigned long sign, previous;
    if (!(high & 0x7ff00000UL))
        return 0;
    sign = high & 0x80000000UL;
    high = (high << 1) | (low >> 31);
    low <<= 1;
    previous = low;
    low += 0x20000000UL;
    high += low < previous;
    if (!high || high >= 0x8fe00000UL)
        return 0x7f800000UL | sign;
    if (high < 0x70200000UL)
        return 0;
    high -= 0x70000000UL;
    high = (high << 1) | (low >> 31);
    low <<= 1;
    high = (high << 1) | (low >> 31);
    return high | sign;
}
