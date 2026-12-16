/* Step upward through the two interleaved CGA banks.
   Only DI changes. Its upper half and the caller's EBX are preserved. */
extern void copy_bank(void);
#pragma aux copy_bank = 0x66 0x8b 0xdf modify exact [ebx];
extern void isolate_bank(void);
#pragma aux isolate_bank = "and bx,0x8000" modify exact [ebx];
extern void clear_bank(void);
#pragma aux clear_bank = "and di,0x7fff" modify exact [edi];
extern void subtract_row(void);
#pragma aux subtract_row = "sub di,0x2000" modify exact [edi];
extern void subtract_alternate_row(void);
#pragma aux subtract_alternate_row = "sub di,0x1fb0" modify exact [edi];
extern unsigned short address_value(void);
#pragma aux address_value = "" value [di] modify exact [];
extern void wrap_bank(void);
#pragma aux wrap_bank = "add di,0x3fb0" modify exact [edi];
extern void restore_bank(void);
#pragma aux restore_bank = 0x66 0x0b 0xfb modify exact [edi];
void step_cga_up(void);
#pragma aux step_cga_up modify exact [edi];
void step_cga_up(void)
{
    copy_bank();
    isolate_bank();
    clear_bank();
    subtract_row();
    if (address_value() >= 0xe000)
        wrap_bank();
    restore_bank();
}
void step_cga_up_alternate(void);
#pragma aux step_cga_up_alternate modify exact [edi];
void step_cga_up_alternate(void)
{
    copy_bank();
    isolate_bank();
    clear_bank();
    subtract_alternate_row();
    if (address_value() >= 0xe050)
        wrap_bank();
    restore_bank();
}