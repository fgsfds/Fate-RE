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

unsigned short current_x87_status(void);
#pragma aux current_x87_status = "db 3eh" "mov ax,word ptr [ebp+4]" value [ax] modify exact [];

RegisterWord use_stack_as_emulator_frame(void);
#pragma aux use_stack_as_emulator_frame = "db 8bh,0ech" value [ebp] modify exact [];

RegisterWord current_emulator_frame(void);
#pragma aux current_emulator_frame = "" value [ebp] modify exact [];

void fnstsw_ax(void)
{
    unsigned short status = current_x87_status();
    RegisterWord frame = use_stack_as_emulator_frame();
    ((volatile unsigned short *)frame)[0x14] = status;
    decode_next();
}

void clear_x87_exceptions(void);
#pragma aux clear_x87_exceptions = "db 3eh,66h,81h,65h,04h,00h,7fh" modify exact [];

void fnclex(void)
{
    clear_x87_exceptions();
    decode_next();
}

unsigned short current_control_word(void);
#pragma aux current_control_word = "db 3eh,66h,8bh,45h,00h" value [ax] modify exact [];

void store_control_word_es_esi(unsigned short value);
#pragma aux store_control_word_es_esi = "db 26h,66h,89h,06h" parm [ax] modify exact [];

void fnstcw(void)
{
    unsigned short control = current_control_word();
    store_control_word_es_esi(control);
    decode_next();
}

extern void exp2_minus_one_x87(RegisterWord address);
#pragma aux exp2_minus_one_x87 "exp2_minus_one" parm [eax] modify exact [eax];

void dispatch_x87_continuation(void);
#pragma aux dispatch_x87_continuation = "db 3eh,0ffh,65h,76h" aborts modify exact [];

#pragma aux f2xm1 aborts modify exact [eax];
void f2xm1(void)
{
    exp2_minus_one_x87(current_fxam_address());
    dispatch_x87_continuation();
}

extern void square_root_x87(RegisterWord address);
#pragma aux square_root_x87 "square_root" parm [eax] modify exact [eax];
extern void sine_x87(RegisterWord address);
#pragma aux sine_x87 "sine" parm [eax] modify exact [eax];
extern void cosine_x87(RegisterWord address);
#pragma aux cosine_x87 "cosine" parm [eax] modify exact [eax];

#pragma aux fsqrt aborts modify exact [eax];
void fsqrt(void)
{
    square_root_x87(current_fxam_address());
    dispatch_x87_continuation();
}

#pragma aux fsin aborts modify exact [eax];
void fsin(void)
{
    sine_x87(current_fxam_address());
    dispatch_x87_continuation();
}

#pragma aux fcos aborts modify exact [eax];
void fcos(void)
{
    cosine_x87(current_fxam_address());
    dispatch_x87_continuation();
}

RegisterWord current_sti_address_eax(void);
#pragma aux current_sti_address_eax = "db 8dh,44h,2eh,1ch" value [eax] modify exact [eax];

RegisterWord current_st0_address_edx(void);
#pragma aux current_st0_address_edx = "db 8dh,54h,2fh,1ch" value [edx] modify exact [edx];

RegisterWord current_sti_address_ebx(void);
#pragma aux current_sti_address_ebx = "db 8dh,5ch,2eh,1ch" value [ebx] modify exact [ebx];

RegisterWord current_st0_address_eax(void);
#pragma aux current_st0_address_eax = "db 8dh,44h,2fh,1ch" value [eax] modify exact [eax];

RegisterWord current_sti_address_edx(void);
#pragma aux current_sti_address_edx = "db 8dh,54h,2eh,1ch" value [edx] modify exact [edx];

extern void add_extended_x87(RegisterWord left, RegisterWord right,
                             RegisterWord destination);
#pragma aux add_extended_x87 "add_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void multiply_extended_x87(RegisterWord left, RegisterWord right,
                                  RegisterWord destination);
#pragma aux multiply_extended_x87 "multiply_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void subtract_extended_x87(RegisterWord left, RegisterWord right,
                                  RegisterWord destination);
#pragma aux subtract_extended_x87 "subtract_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

extern void divide_extended_x87(RegisterWord left, RegisterWord right,
                                RegisterWord destination);
#pragma aux divide_extended_x87 "divide_extended" parm [eax] [edx] [ebx] \
    modify exact [eax ebx ecx edx];

#pragma aux fadd_sti_st0 aborts modify exact [eax ebx ecx edx];
void fadd_sti_st0(void)
{
    RegisterWord left, right, destination;
    left = current_sti_address_eax();
    right = current_st0_address_edx();
    destination = current_sti_address_ebx();
    add_extended_x87(left, right, destination);
    dispatch_x87_continuation();
}

#pragma aux fmul_sti_st0 aborts modify exact [eax ebx ecx edx];
void fmul_sti_st0(void)
{
    RegisterWord left, right, destination;
    left = current_sti_address_eax();
    right = current_st0_address_edx();
    destination = current_sti_address_ebx();
    multiply_extended_x87(left, right, destination);
    dispatch_x87_continuation();
}

#pragma aux fsubr_sti_st0 aborts modify exact [eax ebx ecx edx];
void fsubr_sti_st0(void)
{
    RegisterWord left, right, destination;
    left = current_st0_address_eax();
    right = current_sti_address_edx();
    destination = current_sti_address_ebx();
    subtract_extended_x87(left, right, destination);
    dispatch_x87_continuation();
}

#pragma aux fsub_sti_st0 aborts modify exact [eax ebx ecx edx];
void fsub_sti_st0(void)
{
    RegisterWord left, right, destination;
    left = current_sti_address_eax();
    right = current_st0_address_edx();
    destination = current_sti_address_ebx();
    subtract_extended_x87(left, right, destination);
    dispatch_x87_continuation();
}

#pragma aux fdivr_sti_st0 aborts modify exact [eax ebx ecx edx];
void fdivr_sti_st0(void)
{
    RegisterWord left, right, destination;
    left = current_st0_address_eax();
    right = current_sti_address_edx();
    destination = current_sti_address_ebx();
    divide_extended_x87(left, right, destination);
    dispatch_x87_continuation();
}

#pragma aux fdiv_sti_st0 aborts modify exact [eax ebx ecx edx];
void fdiv_sti_st0(void)
{
    RegisterWord left, right, destination;
    left = current_sti_address_eax();
    right = current_st0_address_edx();
    destination = current_sti_address_ebx();
    divide_extended_x87(left, right, destination);
    dispatch_x87_continuation();
}
