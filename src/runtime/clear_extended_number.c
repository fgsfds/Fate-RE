/* Clear the sign, exponent and significand of an extended number. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedNumber;

void clear_extended_number(ExtendedNumber *);
#pragma aux clear_extended_number parm [ebx] modify exact [];
void clear_extended_number(ExtendedNumber *number)
{
    number->exponent = 0;
    number->high = 0;
    number->low = 0;
}
