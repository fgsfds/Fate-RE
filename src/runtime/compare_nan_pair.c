/* Native Watcom predicates for unordered 80-bit floating-point operands. */
#pragma pack(1)
typedef struct { unsigned long low, high; unsigned short sign_exponent; } ExtendedOperand;
#pragma pack()

extern unsigned short in_si(unsigned short);
#pragma aux in_si = "" parm [si] value [si] modify exact [];
extern unsigned long in_esi(unsigned long);
#pragma aux in_esi = "" parm [esi] value [esi] modify exact [];

int compare_nan_pair(const ExtendedOperand *, const ExtendedOperand *);
#pragma aux compare_nan_pair parm [eax] [edx] value [eax] modify exact [eax];
int compare_nan_pair(const ExtendedOperand *left, const ExtendedOperand *right)
{
    unsigned short exponent = in_si(left->sign_exponent | 0x8000U);
    if ((unsigned short)(exponent + 1U) == 0) {
        unsigned long fraction = in_esi(left->high);
        if (in_esi(fraction + fraction) | left->low) return 2;
    }
    exponent = in_si(right->sign_exponent | 0x8000U);
    if ((unsigned short)(exponent + 1U) == 0) {
        unsigned long fraction = in_esi(right->high);
        if (in_esi(fraction + fraction) | right->low) return 2;
    }
    return 0;
}
