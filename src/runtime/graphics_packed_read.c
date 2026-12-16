/* Read a packed pixel through the active graphics segment. */
extern unsigned char pixel_byte(unsigned char *p);
#pragma aux pixel_byte = "mov al,byte ptr es:[edi]" parm [edi] value [al] modify exact [al];

extern unsigned short clear_pixel_high(unsigned char v);
#pragma aux clear_pixel_high = 0x32 0xe4 parm [al] value [ax] modify exact [ah];

unsigned short read_mono_pixel(unsigned char *p, unsigned int n);
#pragma aux read_mono_pixel parm [edi] [ecx] value [ax] modify exact [eax ecx];
unsigned short read_mono_pixel(unsigned char *p, unsigned int n)
{
    unsigned char v = pixel_byte(p);
    unsigned char count = n;
    count -= 7;
    count = -count;
    v >>= count;
    return clear_pixel_high(v & 1);
}

unsigned short read_two_bit_pixel(unsigned char *p, unsigned int n);
#pragma aux read_two_bit_pixel parm [edi] [ecx] value [ax] modify exact [eax ecx];
unsigned short read_two_bit_pixel(unsigned char *p, unsigned int n)
{
    unsigned char v = pixel_byte(p);
    unsigned char count = n;
    count -= 6;
    count = -count;
    v >>= count;
    return clear_pixel_high(v & 3);
}
