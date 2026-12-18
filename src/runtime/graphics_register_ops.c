/* Register-width conversions and arithmetic used by graphics routines. */

unsigned negate_register_edx(unsigned value);
#pragma aux negate_register_edx parm [edx] value [edx] modify exact [edx];
unsigned negate_register_edx(unsigned value) { return -value; }

unsigned negate_register_ebx(unsigned value);
#pragma aux negate_register_ebx parm [ebx] value [ebx] modify exact [ebx];
unsigned negate_register_ebx(unsigned value) { return -value; }

unsigned sign_extend_word_eax(unsigned value);
#pragma aux sign_extend_word_eax parm [eax] value [eax] modify exact [eax];
unsigned sign_extend_word_eax(unsigned value) { return (int)(short)value; }

unsigned zero_extend_word_eax(unsigned value);
#pragma aux zero_extend_word_eax parm [eax] value [eax] modify exact [eax];
unsigned zero_extend_word_eax(unsigned value) { return (unsigned short)value; }

unsigned sign_extend_word_ebx(unsigned value);
#pragma aux sign_extend_word_ebx parm [ebx] value [ebx] modify exact [ebx];
unsigned sign_extend_word_ebx(unsigned value) { return (int)(short)value; }

unsigned shift_left_8_ebx(unsigned value);
#pragma aux shift_left_8_ebx parm [ebx] value [ebx] modify exact [ebx];
unsigned shift_left_8_ebx(unsigned value) { return value << 8; }

unsigned clear_register_ebx(unsigned value);
#pragma aux clear_register_ebx parm [ebx] value [ebx] modify exact [ebx];
unsigned clear_register_ebx(unsigned value) { return 0; }

unsigned sign_extend_word_ecx(unsigned value);
#pragma aux sign_extend_word_ecx parm [ecx] value [ecx] modify exact [ecx];
unsigned sign_extend_word_ecx(unsigned value) { return (int)(short)value; }

unsigned clear_register_edx(unsigned value);
#pragma aux clear_register_edx parm [edx] value [edx] modify exact [edx];
unsigned clear_register_edx(unsigned value) { return 0; }

unsigned clear_register_eax(unsigned value);
#pragma aux clear_register_eax parm [eax] value [eax] modify exact [eax];
unsigned clear_register_eax(unsigned value) { return 0; }


/* Widen the signed source coordinate into the destination register. */
int sign_extend_si_to_edx(unsigned value);
#pragma aux sign_extend_si_to_edx parm [esi] value [edx] modify exact [edx];
int sign_extend_si_to_edx(unsigned value) { return (short)value; }
