/* Register contracts for the binary64-to-binary32 narrowing helper. */
unsigned long rebase_double_high(unsigned long);
#pragma aux rebase_double_high parm [edx] value [edx] modify exact [edx];
unsigned long rebase_double_high(unsigned long high) { return high - 0x70000000UL; }

unsigned long infinity_pattern(void);
#pragma aux infinity_pattern value [eax] modify exact [eax];
unsigned long infinity_pattern(void) { return 0x7f800000UL; }

unsigned long merge_infinity_sign(unsigned long, unsigned long);
#pragma aux merge_infinity_sign parm [eax] [ebx] value [eax] modify exact [eax];
unsigned long merge_infinity_sign(unsigned long pattern, unsigned long sign) { return pattern | sign; }

unsigned long merge_float_sign(unsigned long, unsigned long);
#pragma aux merge_float_sign parm [edx] [ebx] value [edx] modify exact [edx];
unsigned long merge_float_sign(unsigned long high, unsigned long sign) { return high | sign; }

unsigned long float_result(unsigned long);
#pragma aux float_result parm [edx] value [eax] modify exact [eax];
unsigned long float_result(unsigned long high) { return high; }
