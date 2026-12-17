/* Word operations used by the extended integer rounding paths.
 * Register contracts follow the live operands in those paths. */
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} Extended;
void clear_low_fraction(Extended *, unsigned long);
#pragma aux clear_low_fraction parm [edi] [ecx] modify exact [];
void clear_low_fraction(Extended *n, unsigned long fraction) { n->low ^= fraction; }
void clear_high_fraction(Extended *, unsigned long);
#pragma aux clear_high_fraction parm [edi] [esi] modify exact [];
void clear_high_fraction(Extended *n, unsigned long fraction) { n->high ^= fraction; }
void add_low(Extended *, unsigned long);
#pragma aux add_low parm [edi] [eax] modify exact [];
void add_low(Extended *n, unsigned long increment) { n->low += increment; }
void add_high(Extended *, unsigned long);
#pragma aux add_high parm [edi] [eax] modify exact [];
void add_high(Extended *n, unsigned long increment) { n->high += increment; }
unsigned long low_word(Extended *);
#pragma aux low_word parm [edi] value [ecx] modify exact [];
unsigned long low_word(Extended *n) { return n->low; }
unsigned long high_word(Extended *);
#pragma aux high_word parm [edi] value [esi] modify exact [];
unsigned long high_word(Extended *n) { return n->high; }
