/* Merge the x87 stack-top bits into the emulator status word. */
extern void data_segment(void);
#pragma aux data_segment = "db 3eh" modify exact [];
extern unsigned short *current_frame(void);
#pragma aux current_frame = "" value [ebp] modify exact [];
extern unsigned short current_top_bits(void);
#pragma aux current_top_bits = "" value [bx] modify exact [];
void set_x87_top(void);
#pragma aux set_x87_top modify exact [];
void set_x87_top(void)
{
    data_segment();
    current_frame()[2] |= current_top_bits();
}
