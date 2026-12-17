/* Store individual extended-value fields using the runtime register ABI. */
typedef struct { unsigned long low, high; unsigned short exponent; } Extended;

void store_exponent_eax_ecx(Extended *, unsigned long);
#pragma aux store_exponent_eax_ecx parm [eax] [ecx] modify exact [];
void store_exponent_eax_ecx(Extended *p, unsigned long value) { p->exponent = value; }

void store_exponent_ebx_eax(Extended *, unsigned long);
#pragma aux store_exponent_ebx_eax parm [ebx] [eax] modify exact [];
void store_exponent_ebx_eax(Extended *p, unsigned long value) { p->exponent = value; }

void store_exponent_ebx_edx(Extended *, unsigned long);
#pragma aux store_exponent_ebx_edx parm [ebx] [edx] modify exact [];
void store_exponent_ebx_edx(Extended *p, unsigned long value) { p->exponent = value; }

void store_exponent_edi_eax(Extended *, unsigned long);
#pragma aux store_exponent_edi_eax parm [edi] [eax] modify exact [];
void store_exponent_edi_eax(Extended *p, unsigned long value) { p->exponent = value; }

void store_exponent_edi_edx(Extended *, unsigned long);
#pragma aux store_exponent_edi_edx parm [edi] [edx] modify exact [];
void store_exponent_edi_edx(Extended *p, unsigned long value) { p->exponent = value; }

void store_high_edi_eax(Extended *, unsigned long);
#pragma aux store_high_edi_eax parm [edi] [eax] modify exact [];
void store_high_edi_eax(Extended *p, unsigned long value) { p->high = value; }

void store_high_esi_edx(Extended *, unsigned long);
#pragma aux store_high_esi_edx parm [esi] [edx] modify exact [];
void store_high_esi_edx(Extended *p, unsigned long value) { p->high = value; }
