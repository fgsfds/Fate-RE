/* Register operations that update the decoder state. /zm keeps the
 * continuation jumps in the individual handlers. */
#include "emupop.h"

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts modify exact [];

/* The continuation is an address in CS. The original uses LEA and the
 * register-destination form of SUB EDI,EDI to clear the slot offset. */
extern RegisterWord decoder_address(void);
#pragma aux decoder_address = "lea edx,decode_next" value [edx] modify exact [edx];
extern void clear_top_offset(void);
#pragma aux clear_top_offset = "db 2bh,0ffh" modify exact [edi];

#pragma aux reset_emulator "x87_target_reset_emulator_" aborts modify exact [edi edx];
void reset_emulator(void)
{
    RegisterWord continuation;
    x87_ds();
    *(volatile unsigned short *)current_frame() = 0x033f;
    x87_ds();
    X87_STATUS = 0;
    x87_ds();
    X87_TAGS = 0xffff;
    continuation = decoder_address();
    x87_ds();
    *(volatile RegisterWord *)((char *)current_frame() + 0x76) = continuation;
    clear_top_offset();
    decode_next();
}

/* ST(1) is both numerator and destination. After popping ST(0), EDI
 * selects that register. MOV EBX,EAX uses the register-destination form. */
extern unsigned current_top(void);
#pragma aux current_top = "" value [edi] modify exact [];
extern RegisterWord atan_output(RegisterWord);
#pragma aux atan_output = "db 8bh,0d8h" parm [eax] value [ebx] modify exact [ebx];
extern void arctangent(RegisterWord, RegisterWord, RegisterWord);
#pragma aux arctangent "arctangent" parm [eax] [edx] [ebx] modify exact [eax ebx edx];

#pragma aux fpatan "x87_target_fpatan_" aborts modify exact [eax ebx edx edi];
void fpatan(void)
{
    RegisterWord y;
    unsigned top = current_top();
    RegisterWord x = x87_high(X87_SLOT(current_top()));
    X87_POP(top);
    y = x87_left(X87_SLOT(x87_top_slot(top)));
    arctangent(y, x, atan_output(y));
    x87_continue();
}

/* FPREM1 has its own entry but uses the same helper and condition table
 * as FPREM. Keep the word mask before merging the quotient bits into DH. */
extern unsigned partial_remainder(RegisterWord, RegisterWord);
#pragma aux partial_remainder "partial_remainder" parm [eax] [edx] value [eax] modify exact [eax ebx ecx edx];
extern const unsigned char x87_status_high_bytes[12];
extern unsigned short clear_quotient(unsigned short);
#pragma aux clear_quotient = "and dx,0b8ffh" parm [dx] value [dx] modify exact [dx];
extern unsigned char status_high(void);
#pragma aux status_high = "" value [dh] modify exact [];
extern unsigned short status_word(void);
#pragma aux status_word = "" value [dx] modify exact [];
extern unsigned char keep_dh(unsigned char);
#pragma aux keep_dh = "" parm [dh] value [dh] modify exact [];

#pragma aux fprem1 "x87_target_fprem1_" parm [edi] [esi] aborts modify exact [eax ebx ecx edx];
void fprem1(unsigned top, unsigned peer)
{
    RegisterWord left = x87_left(X87_SLOT(top));
    unsigned quotient = x87_left(partial_remainder(left, X87_SLOT(peer)) & 7);
    x87_ds();
    clear_quotient(X87_STATUS);
    x87_cs();
    keep_dh(status_high() | x87_status_high_bytes[4 + quotient]);
    x87_ds();
    X87_STATUS = status_word();
    x87_continue();
}
