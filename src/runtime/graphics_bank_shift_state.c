/* Read the VBE bank shift and test the 64 KiB window granularity. */
extern unsigned char graphics_bank_shift;
extern void shift_in_cl(unsigned char);
#pragma aux shift_in_cl = "" parm [cl] modify exact [];

void read_bank_shift(void);
#pragma aux read_bank_shift modify exact [ecx];
void read_bank_shift(void)
{
    shift_in_cl(graphics_bank_shift);
}

int bank_shift_is_sixteen(void);
#pragma aux bank_shift_is_sixteen modify exact [eax];
int bank_shift_is_sixteen(void)
{
    return graphics_bank_shift == 16;
}

extern unsigned char current_graphics_bank;
unsigned char read_graphics_bank(void);
#pragma aux read_graphics_bank value [al] modify exact [eax];
unsigned char read_graphics_bank(void)
{
    return current_graphics_bank;
}
