/* Store the x87 indefinite extended-precision value. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedNumber;

void set_extended_indefinite(volatile ExtendedNumber *);
#pragma aux set_extended_indefinite parm [eax] modify exact [];
void set_extended_indefinite(volatile ExtendedNumber *number)
{
    number->exponent = 0xffff;
    number->high = 0;
    number->low = 0;
    ((volatile unsigned char *)&number->high)[3] |= 0xc0;
}
