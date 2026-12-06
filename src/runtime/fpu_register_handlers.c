typedef unsigned long RegisterWord;

RegisterWord current_fxam_address(void);
#pragma aux current_fxam_address = "lea eax,[ebp+edi+1ch]" value [eax] modify exact [];

extern void classify_x87(RegisterWord address);
#pragma aux classify_x87 "classify_x87" parm [eax] modify exact [eax];

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts;

void set_rounding_control(void);
#pragma aux set_rounding_control = "db 3eh" "mov dx,word ptr [ebp]" \
    "and dx,0c00h" modify exact [edx];

extern void round_to_integer(RegisterWord address);
#pragma aux round_to_integer "round_to_integer" parm [eax] modify exact [eax ebx ecx edx];

void fxam(void)
{
    classify_x87(current_fxam_address());
    decode_next();
}

#pragma aux frndint aborts modify [eax ebx ecx edx];
void frndint(void)
{
    RegisterWord address = current_fxam_address();
    set_rounding_control();
    round_to_integer(address);
    decode_next();
}

void fchs(void)
{
    RegisterWord address = current_fxam_address();
    ((unsigned char *)address)[9] ^= 0x80;
    decode_next();
}

void fabs(void)
{
    RegisterWord address = current_fxam_address();
    ((unsigned char *)address)[9] &= 0x7f;
    decode_next();
}
