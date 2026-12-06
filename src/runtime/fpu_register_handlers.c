typedef unsigned long RegisterWord;

RegisterWord current_fxam_address(void);
#pragma aux current_fxam_address = "lea eax,[ebp+edi+1ch]" value [eax] modify exact [];

extern void classify_x87(RegisterWord address);
#pragma aux classify_x87 "classify_x87" parm [eax] modify exact [eax];

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts;

void fxam(void)
{
    classify_x87(current_fxam_address());
    decode_next();
}
