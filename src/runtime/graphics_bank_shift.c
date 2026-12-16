/* Convert VBE window granularity to the bank shift. */
extern unsigned char graphics_bank_shift;
void calculate_bank_shift(int granularity);
#pragma aux calculate_bank_shift parm [ecx] modify exact [eax ecx edx];
void calculate_bank_shift(int granularity)
{
    short count = 64 / granularity;
    graphics_bank_shift = 0;
    while (count > 1) {
        ++graphics_bank_shift;
        count >>= 1;
    }
}
