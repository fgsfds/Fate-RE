/* Replace the low exponent word while preserving the register's upper word. */
unsigned long extended_special_exponent(unsigned long);
#pragma aux extended_special_exponent parm [ecx] value [ecx] modify exact [ecx];
unsigned long extended_special_exponent(unsigned long x) { return (x & 0xffff0000UL) | 0x7fff; }

unsigned long extended_denormal_exponent(unsigned long);
#pragma aux extended_denormal_exponent parm [ecx] value [ecx] modify exact [ecx];
unsigned long extended_denormal_exponent(unsigned long x) { return (x & 0xffff0000UL) | 0x3c01; }
