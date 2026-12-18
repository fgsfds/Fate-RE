/* Low-word assignments used by the software floating-point runtime. */
unsigned fp_set_low_ax_2502(unsigned);
#pragma aux fp_set_low_ax_2502 parm [eax] value [eax] modify exact [eax];
unsigned fp_set_low_ax_2502(unsigned x) { return (x & 0xffff0000UL) | 0x2502; }

unsigned fp_set_low_ax_2504(unsigned);
#pragma aux fp_set_low_ax_2504 parm [eax] value [eax] modify exact [eax];
unsigned fp_set_low_ax_2504(unsigned x) { return (x & 0xffff0000UL) | 0x2504; }

unsigned fp_set_low_ax_2507(unsigned);
#pragma aux fp_set_low_ax_2507 parm [eax] value [eax] modify exact [eax];
unsigned fp_set_low_ax_2507(unsigned x) { return (x & 0xffff0000UL) | 0x2507; }

unsigned fp_set_low_ax_2535(unsigned);
#pragma aux fp_set_low_ax_2535 parm [eax] value [eax] modify exact [eax];
unsigned fp_set_low_ax_2535(unsigned x) { return (x & 0xffff0000UL) | 0x2535; }

unsigned fp_set_low_ax_3ffe(unsigned);
#pragma aux fp_set_low_ax_3ffe parm [eax] value [eax] modify exact [eax];
unsigned fp_set_low_ax_3ffe(unsigned x) { return (x & 0xffff0000UL) | 0x3ffe; }

unsigned fp_set_low_di_3ffe(unsigned);
#pragma aux fp_set_low_di_3ffe parm [edi] value [edi] modify exact [edi];
unsigned fp_set_low_di_3ffe(unsigned x) { return (x & 0xffff0000UL) | 0x3ffe; }

unsigned fp_set_low_di_7fff(unsigned);
#pragma aux fp_set_low_di_7fff parm [edi] value [edi] modify exact [edi];
unsigned fp_set_low_di_7fff(unsigned x) { return (x & 0xffff0000UL) | 0x7fff; }

unsigned fp_set_low_dx_7fff(unsigned);
#pragma aux fp_set_low_dx_7fff parm [edx] value [edx] modify exact [edx];
unsigned fp_set_low_dx_7fff(unsigned x) { return (x & 0xffff0000UL) | 0x7fff; }

unsigned fp_set_low_si_1(unsigned);
#pragma aux fp_set_low_si_1 parm [esi] value [esi] modify exact [esi];
unsigned fp_set_low_si_1(unsigned x) { return (x & 0xffff0000UL) | 0x1; }

unsigned fp_set_low_si_3fff(unsigned);
#pragma aux fp_set_low_si_3fff parm [esi] value [esi] modify exact [esi];
unsigned fp_set_low_si_3fff(unsigned x) { return (x & 0xffff0000UL) | 0x3fff; }

unsigned fp_set_low_si_bfff(unsigned);
#pragma aux fp_set_low_si_bfff parm [esi] value [esi] modify exact [esi];
unsigned fp_set_low_si_bfff(unsigned x) { return (x & 0xffff0000UL) | 0xbfff; }

unsigned fp_set_low_si_ffff(unsigned);
#pragma aux fp_set_low_si_ffff parm [esi] value [esi] modify exact [esi];
unsigned fp_set_low_si_ffff(unsigned x) { return (x & 0xffff0000UL) | 0xffff; }

