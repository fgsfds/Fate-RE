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
