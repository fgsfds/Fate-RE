/* Read the sign words and combine magnitudes for extended comparison. */
#pragma pack(push, 1)
typedef struct { unsigned long low; unsigned short high_low; unsigned long sign_word; } SignFields;
typedef struct { unsigned long low, high; unsigned short exponent; } Extended;
#pragma pack(pop)

unsigned long left_sign_word(const SignFields *);
#pragma aux left_sign_word parm [eax] value [esi] modify exact [esi];
unsigned long left_sign_word(const SignFields *n) { return n->sign_word; }

unsigned long right_sign_word(const SignFields *);
#pragma aux right_sign_word parm [edx] value [edi] modify exact [edi];
unsigned long right_sign_word(const SignFields *n) { return n->sign_word; }

unsigned long left_nan_low(unsigned long high, const SignFields *n);
#pragma aux left_nan_low parm [esi] [eax] value [esi] modify exact [esi];
unsigned long left_nan_low(unsigned long high, const SignFields *n) { return high | n->low; }

/* Preserve the order of reads from the emulated operand state. */
unsigned long merge_magnitudes(unsigned long bits, const volatile Extended *left,
                               const volatile Extended *right);
#pragma aux merge_magnitudes parm [edi] [eax] [edx] value [edi] modify exact [edi];
unsigned long merge_magnitudes(unsigned long bits, const volatile Extended *left,
                               const volatile Extended *right)
{
    bits |= left->low;
    bits |= right->low;
    bits |= left->high;
    bits |= right->high;
    return bits;
}

unsigned same_exponent(unsigned long value, const Extended *n);
#pragma aux same_exponent parm [esi] [edx] value [eax] modify exact [eax];
unsigned same_exponent(unsigned long value, const Extended *n)
{
    return (unsigned short)value == n->exponent;
}

unsigned same_high(unsigned long value, const Extended *n);
#pragma aux same_high parm [edi] [edx] value [eax] modify exact [eax];
unsigned same_high(unsigned long value, const Extended *n) { return value == n->high; }

unsigned same_low(unsigned long value, const Extended *n);
#pragma aux same_low parm [edi] [edx] value [eax] modify exact [eax];
unsigned same_low(unsigned long value, const Extended *n) { return value == n->low; }
