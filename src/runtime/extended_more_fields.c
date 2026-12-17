/* Extended-value field readers for the emulator register ABI. */
typedef struct { unsigned long low, high; unsigned short exponent; } Extended;

unsigned short load_exponent_eax_eax(const Extended *);
#pragma aux load_exponent_eax_eax parm [eax] value [ax] modify exact [ax];
unsigned short load_exponent_eax_eax(const Extended *p) { return p->exponent; }

unsigned short load_exponent_ebx_eax(const Extended *);
#pragma aux load_exponent_ebx_eax parm [ebx] value [ax] modify exact [ax];
unsigned short load_exponent_ebx_eax(const Extended *p) { return p->exponent; }

unsigned short load_exponent_ebx_ecx(const Extended *);
#pragma aux load_exponent_ebx_ecx parm [ebx] value [cx] modify exact [cx];
unsigned short load_exponent_ebx_ecx(const Extended *p) { return p->exponent; }

unsigned short load_exponent_ebx_edx(const Extended *);
#pragma aux load_exponent_ebx_edx parm [ebx] value [dx] modify exact [dx];
unsigned short load_exponent_ebx_edx(const Extended *p) { return p->exponent; }

unsigned short load_exponent_edi_ebx(const Extended *);
#pragma aux load_exponent_edi_ebx parm [edi] value [bx] modify exact [bx];
unsigned short load_exponent_edi_ebx(const Extended *p) { return p->exponent; }

unsigned short load_exponent_edi_ecx(const Extended *);
#pragma aux load_exponent_edi_ecx parm [edi] value [cx] modify exact [cx];
unsigned short load_exponent_edi_ecx(const Extended *p) { return p->exponent; }

unsigned short load_exponent_edx_eax(const Extended *);
#pragma aux load_exponent_edx_eax parm [edx] value [ax] modify exact [ax];
unsigned short load_exponent_edx_eax(const Extended *p) { return p->exponent; }

unsigned short load_exponent_edx_ecx(const Extended *);
#pragma aux load_exponent_edx_ecx parm [edx] value [cx] modify exact [cx];
unsigned short load_exponent_edx_ecx(const Extended *p) { return p->exponent; }

unsigned short load_exponent_esi_eax(const Extended *);
#pragma aux load_exponent_esi_eax parm [esi] value [ax] modify exact [ax];
unsigned short load_exponent_esi_eax(const Extended *p) { return p->exponent; }

unsigned long load_high_eax_eax(const Extended *);
#pragma aux load_high_eax_eax parm [eax] value [eax] modify exact [eax];
unsigned long load_high_eax_eax(const Extended *p) { return p->high; }

unsigned long load_high_eax_edi(const Extended *);
#pragma aux load_high_eax_edi parm [eax] value [edi] modify exact [edi];
unsigned long load_high_eax_edi(const Extended *p) { return p->high; }

unsigned long load_high_ebx_eax(const Extended *);
#pragma aux load_high_ebx_eax parm [ebx] value [eax] modify exact [eax];
unsigned long load_high_ebx_eax(const Extended *p) { return p->high; }

unsigned long load_high_edi_eax(const Extended *);
#pragma aux load_high_edi_eax parm [edi] value [eax] modify exact [eax];
unsigned long load_high_edi_eax(const Extended *p) { return p->high; }

unsigned long load_high_edi_edx(const Extended *);
#pragma aux load_high_edi_edx parm [edi] value [edx] modify exact [edx];
unsigned long load_high_edi_edx(const Extended *p) { return p->high; }

unsigned long load_high_esi_eax(const Extended *);
#pragma aux load_high_esi_eax parm [esi] value [eax] modify exact [eax];
unsigned long load_high_esi_eax(const Extended *p) { return p->high; }

unsigned long load_low_eax_edi(const Extended *);
#pragma aux load_low_eax_edi parm [eax] value [edi] modify exact [edi];
unsigned long load_low_eax_edi(const Extended *p) { return p->low; }

unsigned long load_low_edi_eax(const Extended *);
#pragma aux load_low_edi_eax parm [edi] value [eax] modify exact [eax];
unsigned long load_low_edi_eax(const Extended *p) { return p->low; }

unsigned long load_low_esi_eax(const Extended *);
#pragma aux load_low_esi_eax parm [esi] value [eax] modify exact [eax];
unsigned long load_low_esi_eax(const Extended *p) { return p->low; }
