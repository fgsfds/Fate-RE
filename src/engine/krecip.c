/* "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman.
 * Modified implementation of ENGINE.C krecip and krecipasm.
 * See BUILDLIC.TXT. The lookup returns a signed fixed-point reciprocal. */
extern volatile unsigned long fpuasm;
extern long reciptable[2048];

/* Save the sign separately while the x87 converts the input to binary32. */
extern long reciprocal_bits(long);
#pragma aux reciprocal_bits = \
    "mov dword ptr fpuasm, eax" \
    "fild dword ptr fpuasm" \
    "add eax, eax" \
    "fstp dword ptr fpuasm" \
    "sbb ebx, ebx" \
    parm [eax] value [ebx] modify exact [eax ebx];

extern unsigned long exponent_bits(unsigned long);
#pragma aux exponent_bits = parm [ecx] value [ecx] modify exact [];
extern unsigned long reciprocal_exponent(unsigned long);
#pragma aux reciprocal_exponent = \
    "sub ecx, 3f800000h" "shr ecx, 23" \
    parm [ecx] value [ecx] modify exact [ecx];

extern long shift_reciprocal(long, unsigned long);
#pragma aux shift_reciprocal = "sar eax, cl" parm [eax] [ecx] value [eax] modify exact [eax];

long krecip(long number)
{
    long sign_mask = reciprocal_bits(number);
    unsigned long bits = fpuasm;
    unsigned long shift = exponent_bits(bits);
    /* The high eleven fraction bits select one of 2048 four-byte entries. */
    unsigned long byte_offset = (bits & 0x7ff000UL) >> 10;

    shift = reciprocal_exponent(shift);
    /* SAR masks the shift to five bits. Negative inputs complement the result. */
    return shift_reciprocal(*(const long *)((const char *)reciptable + byte_offset),
                            shift) ^ sign_mask;
}
