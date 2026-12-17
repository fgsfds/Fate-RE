/* Convert a signed 32-bit integer to the emulator's extended format. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedNumber;

unsigned extend_integer_model(long value, ExtendedNumber *out);
#pragma aux extend_integer_model parm [eax] [edx] value [eax] modify exact [eax edx];
unsigned extend_integer_model(long value, ExtendedNumber *out)
{
    unsigned long magnitude = (unsigned long)value;
    unsigned short exponent = 0x401e;

    if (value < 0) {
        magnitude = 0UL - magnitude;
        exponent = 0xc01e;
    }
    if (magnitude) {
        while (!(magnitude & 0x80000000UL)) {
            magnitude <<= 1;
            --exponent;
        }
    } else {
        exponent = 0;
    }
    out->low = 0;
    out->high = magnitude;
    out->exponent = exponent;
    return 0;
}
