/* Unsigned word operations used by the software floating-point runtime.
 * Shift counts at these call sites are in the range 0..31.
 */
unsigned negate_word_eax(unsigned);
#pragma aux negate_word_eax parm [eax] value [eax] modify exact [eax];
unsigned negate_word_eax(unsigned value) { return 0U - value; }
unsigned negate_word_edx(unsigned);
#pragma aux negate_word_edx parm [edx] value [edx] modify exact [edx];
unsigned negate_word_edx(unsigned value) { return 0U - value; }
unsigned negate_word_ebx(unsigned);
#pragma aux negate_word_ebx parm [ebx] value [ebx] modify exact [ebx];
unsigned negate_word_ebx(unsigned value) { return 0U - value; }

unsigned shift_word_left_eax(unsigned, unsigned);
#pragma aux shift_word_left_eax parm [eax] [ecx] value [eax] modify exact [eax];
unsigned shift_word_left_eax(unsigned value, unsigned count) { return value << count; }
unsigned shift_word_left_edx(unsigned, unsigned);
#pragma aux shift_word_left_edx parm [edx] [ecx] value [edx] modify exact [edx];
unsigned shift_word_left_edx(unsigned value, unsigned count) { return value << count; }

/* Compare the 16-bit words used by floating-point normalization. */
extern unsigned short exponent_cx(void);
#pragma aux exponent_cx = "" value [cx] modify exact [];
int exponent_special(void);
#pragma aux exponent_special value [eax] modify exact [eax];
int exponent_special(void) { return exponent_cx() == 0x7fff; }

extern unsigned short boundary_dx(void);
#pragma aux boundary_dx = "" value [dx] modify exact [];
int word_is_boundary(void);
#pragma aux word_is_boundary value [eax] modify exact [eax];
int word_is_boundary(void) { return boundary_dx() == 0x400; }
