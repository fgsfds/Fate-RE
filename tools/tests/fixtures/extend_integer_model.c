/* Research model of the signed integer conversion. Not linked in production.
 * The output has a 64-bit explicit significand and a sign/exponent word.
 */
typedef struct { unsigned long low, high; unsigned short exponent; } Extended;

/* The caller handles zero before scanning the most significant set bit. */
extern unsigned highest_bit(unsigned long);
#pragma aux highest_bit = "bsr ecx,eax" parm [eax] value [ecx] modify exact [ecx];

unsigned extend_integer_model(unsigned long, volatile Extended *);
#pragma aux extend_integer_model parm [eax] [edx] value [eax] modify exact [eax edx];
unsigned extend_integer_model(unsigned long bits, volatile Extended *destination)
{
    unsigned long sign = bits & 0x80000000UL;
    unsigned long magnitude = sign ? 0UL - bits : bits;
    unsigned index, shift;
    if (!magnitude) {
        destination->low = 0;
        destination->high = 0;
        destination->exponent = 0;
    } else {
        index = highest_bit(magnitude);
        shift = 31 - index;
        destination->low = 0;
        destination->high = magnitude << shift;
        destination->exponent = (unsigned short)((sign ? 0xbfff : 0x3fff) + index);
    }
    return 0;
}
