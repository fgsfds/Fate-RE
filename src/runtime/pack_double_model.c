/* Pack an extended significand as binary64. Return the x87 exception
 * notification code when the caller must signal overflow. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} ExtendedDouble;

typedef struct {
    unsigned long low, high;
} PackedDouble;

unsigned pack_double_model(const ExtendedDouble *, PackedDouble *);
#pragma aux pack_double_model parm [eax] [edi] value [eax] modify exact [eax];
unsigned pack_double_model(const ExtendedDouble *number, PackedDouble *result)
{
    unsigned long low = number->low, high = number->high;
    unsigned long mask = 0xfffff800UL, sign, carry, previous;
    unsigned short exponent = number->exponent, adjusted;
    unsigned distance;

    if (low & 0x400UL) {
        if (!(low & 0x3ffUL))
            mask = 0xfffff000UL;
        low += 0x800UL;
        if (low < 0x800UL && ++high == 0) {
            high = 0x80000000UL;
            ++exponent;
        }
    }
    low &= mask;
    sign = (unsigned long)(exponent & 0x8000) << 16;
    adjusted = (unsigned short)((exponent & 0x7fff) - 0x3c00);

    if (adjusted < 0x7ff) {
        if (!adjusted) {
            result->low = (low >> 12) | (high << 20);
            result->high = sign | ((high & 0x7fffffffUL) >> 12);
        } else {
            result->low = (low >> 11) | (high << 21);
            result->high = sign | ((unsigned long)adjusted << 20)
                         | ((high >> 11) & 0xfffffUL);
        }
        return 0;
    }
    if (adjusted < 0xc400) {
        result->low = (low >> 11) | (high << 21);
        result->high = sign | 0x7ff00000UL | ((high >> 11) & 0xfffffUL);
        return adjusted == 0x43ff ? 0 : 0x8408;
    }
    if (adjusted < 0xffcc) {
        result->low = result->high = 0;
        return 0;
    }

    distance = 12 + (0x10000UL - adjusted);
    /* The original variable shifts mask the count to five bits. */
    if (distance == 64)
        distance = 32;
    if (distance < 32) {
        carry = (low >> (distance - 1)) & 1;
        low = (high << (32 - distance)) | (low >> distance);
        high >>= distance;
    } else {
        carry = distance == 32 ? low >> 31 : (high >> (distance - 33)) & 1;
        low = high >> (distance - 32);
        high = 0;
    }
    previous = low;
    low += carry;
    if (low < previous)
        ++high;
    result->low = low;
    result->high = high;
    return 0;
}

