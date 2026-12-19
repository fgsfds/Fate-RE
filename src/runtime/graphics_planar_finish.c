/* Finish a planar span with the partial-byte mask and restore DH.
   The device ABI supplies BL, BH, DX and ES:EDI. */
extern unsigned char remainder(void);
#pragma aux remainder = "" value [bl] modify exact [];
extern unsigned char remainder_reg(unsigned char);
#pragma aux remainder_reg = "" parm [bl] value [bl] modify exact [];
extern void low_index(unsigned char);
#pragma aux low_index = "" parm [al] modify exact [];
extern void high_index(unsigned char);
#pragma aux high_index = "" parm [ah] modify exact [];
extern unsigned char mask_value(void);
#pragma aux mask_value = "" value [ah] modify exact [];
extern unsigned char mask_reg(unsigned char);
#pragma aux mask_reg = "" parm [ah] value [ah] modify exact [];
extern unsigned char mask_shift(void);
#pragma aux mask_shift = 0x8a 0xcb value [cl] modify exact [cl];
extern unsigned char shift_mask(void);
#pragma aux shift_mask = "shr ah,cl" value [ah] modify exact [ah];
extern void send_mask(void);
#pragma aux send_mask = "out dx,ax" "xchg byte ptr es:[edi],bh" modify exact [bh];
extern void finish_port(unsigned char);
#pragma aux finish_port = 0x8a 0xf3 parm [bl] modify exact [dh];
void finish_planar_span(void);
#pragma aux finish_planar_span modify exact [eax ebx ecx edx];
void finish_planar_span(void)
{
    if (remainder_reg(remainder() & 7)) {
        unsigned char mask;
        low_index(8);
        high_index(0xff);
        mask = mask_value();
        mask_shift();
        mask = shift_mask();
        mask = mask_reg(~mask);
        send_mask();
    }
    finish_port(remainder());
}