/* Word extraction and sign/exponent masks in the software floating runtime. */
unsigned shift_word_high(unsigned);
#pragma aux shift_word_high parm [esi] value [esi] modify exact [esi];
unsigned shift_word_high(unsigned x) { return x << 16; }

unsigned mask_word_low(unsigned);
#pragma aux mask_word_low parm [esi] value [esi] modify exact [esi];
unsigned mask_word_low(unsigned x) { return x & 0xffffU; }

unsigned shift_signed_high_edi(unsigned);
#pragma aux shift_signed_high_edi parm [edi] value [edi] modify exact [edi];
unsigned shift_signed_high_edi(unsigned x) { return (unsigned)((long)x >> 16); }

unsigned shift_signed_high_ecx(unsigned);
#pragma aux shift_signed_high_ecx parm [ecx] value [ecx] modify exact [ecx];
unsigned shift_signed_high_ecx(unsigned x) { return (unsigned)((long)x >> 16); }

unsigned mask_signed_exponent_edi(unsigned);
#pragma aux mask_signed_exponent_edi parm [edi] value [edi] modify exact [edi];
unsigned mask_signed_exponent_edi(unsigned x) { return x & 0x80007fffU; }

unsigned mask_signed_exponent_ecx(unsigned);
#pragma aux mask_signed_exponent_ecx parm [ecx] value [ecx] modify exact [ecx];
unsigned mask_signed_exponent_ecx(unsigned x) { return x & 0x80007fffU; }
