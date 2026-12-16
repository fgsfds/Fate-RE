/* Select CRTC register 35h when the requested graphics bank changes. */
extern unsigned char current_graphics_bank, graphics_bank_shift;
extern unsigned char high_byte(unsigned char);
#pragma aux high_byte = 0x8a 0xe0 parm [al] value [ah] modify exact [ah];
extern unsigned char high_reg(unsigned char);
#pragma aux high_reg = "" parm [ah] value [ah] modify exact [];
extern void write_crtc_bank(unsigned char, unsigned char);
#pragma aux write_crtc_bank = "push edx" "mov dx,0x3d4" "out dx,al" "inc dx" "in al,dx" "and ax,0xff0" 0x0a 0xc4 "out dx,al" "pop edx" parm [ah] [al] modify exact [ax];
void select_crtc_bank(unsigned bank);
#pragma aux select_crtc_bank parm [eax] modify exact [eax edx];
void select_crtc_bank(unsigned bank)
{
    if ((unsigned char)bank != current_graphics_bank) {
        unsigned char bits = high_byte(bank);
        current_graphics_bank = bank;
        if (graphics_bank_shift == 16) {
            bits = high_reg(bits << 1);
            bits = high_reg(bits << 1);
        }
        write_crtc_bank(bits, 0x35);
    }
}
