typedef unsigned long RegisterWord;

RegisterWord current_m64_low(void);
#pragma aux current_m64_low = "db 26h,8bh,06h" value [eax] modify exact [eax];

RegisterWord current_m64_high(void);
#pragma aux current_m64_high = "db 26h,8bh,56h,04h" value [edx] modify exact [edx];

RegisterWord current_m64_scratch_ebx(void);
#pragma aux current_m64_scratch_ebx = "db 8dh,5dh,6ch" value [ebx] modify exact [ebx];

extern void extend_double_from_c(RegisterWord low, RegisterWord high,
                                 RegisterWord destination);
#pragma aux extend_double_from_c "extend_double" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

RegisterWord current_m64_top_eax(void);
#pragma aux current_m64_top_eax = "db 8dh,44h,2fh,1ch" value [eax] modify exact [eax];

RegisterWord current_m64_scratch_edx(void);
#pragma aux current_m64_scratch_edx = "db 8dh,55h,6ch" value [edx] modify exact [edx];

RegisterWord current_m64_top_ebx(void);
#pragma aux current_m64_top_ebx = "db 8dh,5ch,2fh,1ch" value [ebx] modify exact [ebx];

extern void subtract_extended_from_c(RegisterWord left, RegisterWord right,
                                     RegisterWord destination);
#pragma aux subtract_extended_from_c "subtract_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void divide_extended_from_c(RegisterWord left, RegisterWord right,
                                   RegisterWord destination);
#pragma aux divide_extended_from_c "divide_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

RegisterWord current_m64_scratch_eax(void);
#pragma aux current_m64_scratch_eax = "db 8dh,45h,6ch" value [eax] modify exact [eax];

RegisterWord current_m64_top_edx(void);
#pragma aux current_m64_top_edx = "db 8dh,54h,2fh,1ch" value [edx] modify exact [edx];

void dispatch_m64_arithmetic(void);
#pragma aux dispatch_m64_arithmetic = "db 3eh,0ffh,65h,76h" aborts modify exact [];

void fsub_m64real(void);
#pragma aux fsub_m64real aborts modify exact [eax ebx ecx edx];
void fsub_m64real(void)
{
    RegisterWord low, high, scratch, left, right, destination;
    low = current_m64_low();
    high = current_m64_high();
    scratch = current_m64_scratch_ebx();
    extend_double_from_c(low, high, scratch);
    left = current_m64_top_eax();
    right = current_m64_scratch_edx();
    destination = current_m64_top_ebx();
    subtract_extended_from_c(left, right, destination);
    dispatch_m64_arithmetic();
}

void fsubr_m64real(void);
#pragma aux fsubr_m64real aborts modify exact [eax ebx ecx edx];
void fsubr_m64real(void)
{
    RegisterWord low, high, scratch, left, right, destination;
    low = current_m64_low();
    high = current_m64_high();
    scratch = current_m64_scratch_ebx();
    extend_double_from_c(low, high, scratch);
    left = current_m64_scratch_eax();
    right = current_m64_top_edx();
    destination = current_m64_top_ebx();
    subtract_extended_from_c(left, right, destination);
    dispatch_m64_arithmetic();
}

void fdiv_m64real(void);
#pragma aux fdiv_m64real aborts modify exact [eax ebx ecx edx];
void fdiv_m64real(void)
{
    RegisterWord low, high, scratch, left, right, destination;
    low = current_m64_low();
    high = current_m64_high();
    scratch = current_m64_scratch_ebx();
    extend_double_from_c(low, high, scratch);
    left = current_m64_top_eax();
    right = current_m64_scratch_edx();
    destination = current_m64_top_ebx();
    divide_extended_from_c(left, right, destination);
    dispatch_m64_arithmetic();
}

void fdivr_m64real(void);
#pragma aux fdivr_m64real aborts modify exact [eax ebx ecx edx];
void fdivr_m64real(void)
{
    RegisterWord low, high, scratch, left, right, destination;
    low = current_m64_low();
    high = current_m64_high();
    scratch = current_m64_scratch_ebx();
    extend_double_from_c(low, high, scratch);
    left = current_m64_scratch_eax();
    right = current_m64_top_edx();
    destination = current_m64_top_ebx();
    divide_extended_from_c(left, right, destination);
    dispatch_m64_arithmetic();
}
