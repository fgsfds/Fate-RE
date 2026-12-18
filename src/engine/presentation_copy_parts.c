unsigned presentation_dword_count(unsigned);
#pragma aux presentation_dword_count parm [ecx] value [ecx] modify exact [ecx];
unsigned presentation_dword_count(unsigned bytes) { return bytes >> 2; }
unsigned presentation_copy_odd(unsigned);
#pragma aux presentation_copy_odd parm [ecx] value [eax] modify exact [eax];
unsigned presentation_copy_odd(unsigned bytes) { if (bytes & 1) return bytes; return 0; }
