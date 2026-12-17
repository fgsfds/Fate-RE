/* Sign-bit operations on the exponent of a ten-byte extended value. */
void toggle_sign_ebx(volatile unsigned char *);
#pragma aux toggle_sign_ebx parm [ebx] modify exact [];
void toggle_sign_ebx(volatile unsigned char *p) { p[9] ^= 0x80; }
void toggle_sign_edi(volatile unsigned char *);
#pragma aux toggle_sign_edi parm [edi] modify exact [];
void toggle_sign_edi(volatile unsigned char *p) { p[9] ^= 0x80; }
void clear_sign_edi(volatile unsigned char *);
#pragma aux clear_sign_edi parm [edi] modify exact [];
void clear_sign_edi(volatile unsigned char *p) { p[9] &= 0x7f; }
