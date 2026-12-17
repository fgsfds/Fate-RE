/* Word operations used by the software floating-point runtime. */
unsigned fp_add_eax_1c(unsigned);
#pragma aux fp_add_eax_1c parm [eax] value [eax] modify exact [eax];
unsigned fp_add_eax_1c(unsigned value) { return value + 28U; }

unsigned fp_add_eax_80(unsigned);
#pragma aux fp_add_eax_80 parm [eax] value [eax] modify exact [eax];
unsigned fp_add_eax_80(unsigned value) { return value + 128U; }

unsigned fp_and_eax_7fff7fff(unsigned);
#pragma aux fp_and_eax_7fff7fff parm [eax] value [eax] modify exact [eax];
unsigned fp_and_eax_7fff7fff(unsigned value) { return value & 2147450879U; }

unsigned fp_and_eax_7fffffff(unsigned);
#pragma aux fp_and_eax_7fffffff parm [eax] value [eax] modify exact [eax];
unsigned fp_and_eax_7fffffff(unsigned value) { return value & 2147483647U; }

unsigned fp_and_ebx_3800(unsigned);
#pragma aux fp_and_ebx_3800 parm [ebx] value [ebx] modify exact [ebx];
unsigned fp_and_ebx_3800(unsigned value) { return value & 14336U; }

unsigned fp_and_ebx_8000(unsigned);
#pragma aux fp_and_ebx_8000 parm [ebx] value [ebx] modify exact [ebx];
unsigned fp_and_ebx_8000(unsigned value) { return value & 32768U; }

unsigned fp_and_ecx_7fff(unsigned);
#pragma aux fp_and_ecx_7fff parm [ecx] value [ecx] modify exact [ecx];
unsigned fp_and_ecx_7fff(unsigned value) { return value & 32767U; }

unsigned fp_and_edi_7fff(unsigned);
#pragma aux fp_and_edi_7fff parm [edi] value [edi] modify exact [edi];
unsigned fp_and_edi_7fff(unsigned value) { return value & 32767U; }

unsigned fp_and_esi_7fff(unsigned);
#pragma aux fp_and_esi_7fff parm [esi] value [esi] modify exact [esi];
unsigned fp_and_esi_7fff(unsigned value) { return value & 32767U; }

unsigned fp_or_eax_40000000(unsigned);
#pragma aux fp_or_eax_40000000 parm [eax] value [eax] modify exact [eax];
unsigned fp_or_eax_40000000(unsigned value) { return value | 1073741824U; }

unsigned fp_or_eax_80000000(unsigned);
#pragma aux fp_or_eax_80000000 parm [eax] value [eax] modify exact [eax];
unsigned fp_or_eax_80000000(unsigned value) { return value | 2147483648U; }

unsigned fp_or_eax_ff000000(unsigned);
#pragma aux fp_or_eax_ff000000 parm [eax] value [eax] modify exact [eax];
unsigned fp_or_eax_ff000000(unsigned value) { return value | 4278190080U; }

unsigned fp_or_edx_40000000(unsigned);
#pragma aux fp_or_edx_40000000 parm [edx] value [edx] modify exact [edx];
unsigned fp_or_edx_40000000(unsigned value) { return value | 1073741824U; }

unsigned fp_or_edx_7ff00000(unsigned);
#pragma aux fp_or_edx_7ff00000 parm [edx] value [edx] modify exact [edx];
unsigned fp_or_edx_7ff00000(unsigned value) { return value | 2146435072U; }

unsigned fp_or_edx_80000000(unsigned);
#pragma aux fp_or_edx_80000000 parm [edx] value [edx] modify exact [edx];
unsigned fp_or_edx_80000000(unsigned value) { return value | 2147483648U; }

unsigned fp_or_esi_3ffa0000(unsigned);
#pragma aux fp_or_esi_3ffa0000 parm [esi] value [esi] modify exact [esi];
unsigned fp_or_esi_3ffa0000(unsigned value) { return value | 1073348608U; }

unsigned fp_or_esi_3ffe0000(unsigned);
#pragma aux fp_or_esi_3ffe0000 parm [esi] value [esi] modify exact [esi];
unsigned fp_or_esi_3ffe0000(unsigned value) { return value | 1073610752U; }

unsigned fp_or_esi_40010000(unsigned);
#pragma aux fp_or_esi_40010000 parm [esi] value [esi] modify exact [esi];
unsigned fp_or_esi_40010000(unsigned value) { return value | 1073807360U; }

unsigned fp_or_esi_40030000(unsigned);
#pragma aux fp_or_esi_40030000 parm [esi] value [esi] modify exact [esi];
unsigned fp_or_esi_40030000(unsigned value) { return value | 1073938432U; }

unsigned fp_or_esi_bff20000(unsigned);
#pragma aux fp_or_esi_bff20000 parm [esi] value [esi] modify exact [esi];
unsigned fp_or_esi_bff20000(unsigned value) { return value | 3220307968U; }

unsigned fp_or_esi_bffe0000(unsigned);
#pragma aux fp_or_esi_bffe0000 parm [esi] value [esi] modify exact [esi];
unsigned fp_or_esi_bffe0000(unsigned value) { return value | 3221094400U; }

unsigned fp_sar_ecx_14(unsigned);
#pragma aux fp_sar_ecx_14 parm [ecx] value [ecx] modify exact [ecx];
unsigned fp_sar_ecx_14(unsigned value) { return (unsigned)((long)value >> 20); }

unsigned fp_sar_ecx_17(unsigned);
#pragma aux fp_sar_ecx_17 parm [ecx] value [ecx] modify exact [ecx];
unsigned fp_sar_ecx_17(unsigned value) { return (unsigned)((long)value >> 23); }

unsigned fp_shl_eax_b(unsigned);
#pragma aux fp_shl_eax_b parm [eax] value [eax] modify exact [eax];
unsigned fp_shl_eax_b(unsigned value) { return value << 11U; }

unsigned fp_shl_eax_10(unsigned);
#pragma aux fp_shl_eax_10 parm [eax] value [eax] modify exact [eax];
unsigned fp_shl_eax_10(unsigned value) { return value << 16U; }

unsigned fp_shl_eax_16(unsigned);
#pragma aux fp_shl_eax_16 parm [eax] value [eax] modify exact [eax];
unsigned fp_shl_eax_16(unsigned value) { return value << 22U; }

unsigned fp_shl_eax_19(unsigned);
#pragma aux fp_shl_eax_19 parm [eax] value [eax] modify exact [eax];
unsigned fp_shl_eax_19(unsigned value) { return value << 25U; }

unsigned fp_shl_ebx_10(unsigned);
#pragma aux fp_shl_ebx_10 parm [ebx] value [ebx] modify exact [ebx];
unsigned fp_shl_ebx_10(unsigned value) { return value << 16U; }

unsigned fp_shl_ebx_16(unsigned);
#pragma aux fp_shl_ebx_16 parm [ebx] value [ebx] modify exact [ebx];
unsigned fp_shl_ebx_16(unsigned value) { return value << 22U; }

unsigned fp_shl_ecx_19(unsigned);
#pragma aux fp_shl_ecx_19 parm [ecx] value [ecx] modify exact [ecx];
unsigned fp_shl_ecx_19(unsigned value) { return value << 25U; }

unsigned fp_shr_ebx_b(unsigned);
#pragma aux fp_shr_ebx_b parm [ebx] value [ebx] modify exact [ebx];
unsigned fp_shr_ebx_b(unsigned value) { return value >> 11U; }

unsigned fp_shr_edx_b(unsigned);
#pragma aux fp_shr_edx_b parm [edx] value [edx] modify exact [edx];
unsigned fp_shr_edx_b(unsigned value) { return value >> 11U; }

unsigned fp_shr_edx_c(unsigned);
#pragma aux fp_shr_edx_c parm [edx] value [edx] modify exact [edx];
unsigned fp_shr_edx_c(unsigned value) { return value >> 12U; }

unsigned fp_shr_esi_10(unsigned);
#pragma aux fp_shr_esi_10 parm [esi] value [esi] modify exact [esi];
unsigned fp_shr_esi_10(unsigned value) { return value >> 16U; }

unsigned fp_sub_ecx_3ffe(unsigned);
#pragma aux fp_sub_ecx_3ffe parm [ecx] value [ecx] modify exact [ecx];
unsigned fp_sub_ecx_3ffe(unsigned value) { return value - 16382U; }

unsigned fp_xor_edx_80000000(unsigned);
#pragma aux fp_xor_edx_80000000 parm [edx] value [edx] modify exact [edx];
unsigned fp_xor_edx_80000000(unsigned value) { return value ^ 2147483648U; }
