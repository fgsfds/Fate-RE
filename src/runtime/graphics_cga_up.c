typedef union { unsigned full; unsigned short word[2]; } CgaWord;
extern unsigned cursor_edi(void);
#pragma aux cursor_edi = "" value [edi] modify exact [];
extern void set_cursor_edi(unsigned);
#pragma aux set_cursor_edi = "" parm [edi] modify exact [];
/* Step upward through the two interleaved CGA banks.
   Only DI changes. Its upper half and the caller's EBX are preserved. */
extern void copy_bank(void);
#pragma aux copy_bank = 0x66 0x8b 0xdf modify exact [ebx];
extern void isolate_bank(void);
#pragma aux isolate_bank = "and bx,0x8000" modify exact [ebx];
extern unsigned short cursor_low(void);
#pragma aux cursor_low = "" value [di] modify exact [];
extern void set_cursor_low(unsigned short);
#pragma aux set_cursor_low = "" parm [di] modify exact [];
#define clear_bank() set_cursor_low(cursor_low() & 0x7fff)
#define subtract_row() do { CgaWord w; w.full=cursor_edi(); w.word[0] -= 0x2000; set_cursor_edi(w.full); } while(0)
#define subtract_alternate_row() do { CgaWord w; w.full=cursor_edi(); w.word[0] -= 0x1fb0; set_cursor_edi(w.full); } while(0)
extern unsigned short address_value(void);
#pragma aux address_value = "" value [di] modify exact [];
#define wrap_bank() do { CgaWord w; w.full=cursor_edi(); w.word[0] += 0x3fb0; set_cursor_edi(w.full); } while(0)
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