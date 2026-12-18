/* Register updates for the planar page packing loops. */
unsigned long nextpage_planar_shift_second(unsigned long);
#pragma aux nextpage_planar_shift_second parm [ebx] value [ebx] modify exact [ebx];
unsigned long nextpage_planar_shift_second(unsigned long value) { return value << 16; }

unsigned long nextpage_planar_advance_source(unsigned long);
#pragma aux nextpage_planar_advance_source parm [esi] value [esi] modify exact [esi];
unsigned long nextpage_planar_advance_source(unsigned long value) { return value + 32; }

unsigned long nextpage_planar_advance_dest(unsigned long);
#pragma aux nextpage_planar_advance_dest parm [edi] value [edi] modify exact [edi];
unsigned long nextpage_planar_advance_dest(unsigned long value) { return value + 8; }

unsigned nextpage_planar_decrement(unsigned);
#pragma aux nextpage_planar_decrement parm [ecx] value [ecx] modify exact [ecx];
unsigned nextpage_planar_decrement(unsigned value) { return value - 1; }

unsigned long nextpage_planar_advance_single_source(unsigned long);
#pragma aux nextpage_planar_advance_single_source parm [esi] value [esi] modify exact [esi];
unsigned long nextpage_planar_advance_single_source(unsigned long value) { return value + 16; }

unsigned long nextpage_planar_advance_single_dest(unsigned long);
#pragma aux nextpage_planar_advance_single_dest parm [edi] value [edi] modify exact [edi];
unsigned long nextpage_planar_advance_single_dest(unsigned long value) { return value + 4; }
