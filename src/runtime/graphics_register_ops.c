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

int sx_si_to_ecx(unsigned value);
#pragma aux sx_si_to_ecx parm [esi] value [ecx] modify exact [ecx];
int sx_si_to_ecx(unsigned value) { return (short)value; }

int sx_cx_to_eax(unsigned value);
#pragma aux sx_cx_to_eax parm [ecx] value [eax] modify exact [eax];
int sx_cx_to_eax(unsigned value) { return (short)value; }

int sx_dx_to_ecx(unsigned value);
#pragma aux sx_dx_to_ecx parm [edx] value [ecx] modify exact [ecx];
int sx_dx_to_ecx(unsigned value) { return (short)value; }

int sx_ax_to_ecx(unsigned value);
#pragma aux sx_ax_to_ecx parm [eax] value [ecx] modify exact [ecx];
int sx_ax_to_ecx(unsigned value) { return (short)value; }

int sx_ax_to_ebx(unsigned value);
#pragma aux sx_ax_to_ebx parm [eax] value [ebx] modify exact [ebx];
int sx_ax_to_ebx(unsigned value) { return (short)value; }

unsigned zx_di_to_ecx(unsigned value);
#pragma aux zx_di_to_ecx parm [edi] value [ecx] modify exact [ecx];
unsigned zx_di_to_ecx(unsigned value) { return (unsigned short)value; }

unsigned zx_dx_to_eax(unsigned value);
#pragma aux zx_dx_to_eax parm [edx] value [eax] modify exact [eax];
unsigned zx_dx_to_eax(unsigned value) { return (unsigned short)value; }

unsigned zx_dx_to_ecx(unsigned value);
#pragma aux zx_dx_to_ecx parm [edx] value [ecx] modify exact [ecx];
unsigned zx_dx_to_ecx(unsigned value) { return (unsigned short)value; }

unsigned zx_di_to_ebx(unsigned value);
#pragma aux zx_di_to_ebx parm [edi] value [ebx] modify exact [ebx];
unsigned zx_di_to_ebx(unsigned value) { return (unsigned short)value; }

int sx_ax_to_edi(unsigned value);
#pragma aux sx_ax_to_edi parm [eax] value [edi] modify exact [edi];
int sx_ax_to_edi(unsigned value) { return (short)value; }

int sx_dx_to_esi(unsigned value);
#pragma aux sx_dx_to_esi parm [edx] value [esi] modify exact [esi];
int sx_dx_to_esi(unsigned value) { return (short)value; }

int sx_bx_to_eax(unsigned value);
#pragma aux sx_bx_to_eax parm [ebx] value [eax] modify exact [eax];
int sx_bx_to_eax(unsigned value) { return (short)value; }

unsigned zx_di_to_esi(unsigned value);
#pragma aux zx_di_to_esi parm [edi] value [esi] modify exact [esi];
unsigned zx_di_to_esi(unsigned value) { return (unsigned short)value; }

unsigned zx_ax_to_ebx(unsigned value);
#pragma aux zx_ax_to_ebx parm [eax] value [ebx] modify exact [ebx];
unsigned zx_ax_to_ebx(unsigned value) { return (unsigned short)value; }

unsigned zx_ax_to_ecx(unsigned value);
#pragma aux zx_ax_to_ecx parm [eax] value [ecx] modify exact [ecx];
unsigned zx_ax_to_ecx(unsigned value) { return (unsigned short)value; }

int sx_dx_to_eax(unsigned value);
#pragma aux sx_dx_to_eax parm [edx] value [eax] modify exact [eax];
int sx_dx_to_eax(unsigned value) { return (short)value; }
