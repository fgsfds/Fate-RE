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

/* Maximum shift counts for signed and unsigned integer packing. */
unsigned char signed_integer_limit(void);
#pragma aux signed_integer_limit value [bl] modify exact [ebx];
unsigned char signed_integer_limit(void)
{
    return 31;
}

unsigned char unsigned_integer_limit(void);
#pragma aux unsigned_integer_limit value [bl] modify exact [ebx];
unsigned char unsigned_integer_limit(void)
{
    return 32;
}

/* Initial flags for signed integer packing. */
unsigned char signed_integer_pack_flags(void);
#pragma aux signed_integer_pack_flags value [bl] modify exact [ebx];
unsigned char signed_integer_pack_flags(void)
{
    return 0xa0;
}
