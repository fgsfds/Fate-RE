/* Extract the sign byte of an extended exponent for signed conversion. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedNumber;

unsigned char extended_sign_byte(const ExtendedNumber *);
#pragma aux extended_sign_byte parm [eax] value [bh] modify exact [ebx];
unsigned char extended_sign_byte(const ExtendedNumber *number)
{
    return ((const unsigned char *)number)[9];
}
