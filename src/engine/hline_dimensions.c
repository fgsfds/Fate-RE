/* Patch the immediate operands used by the horizontal span rasterizer. */
extern volatile unsigned char machxbits1[], machxbits2[], machxbits3[];
void hline_x_bits_stores(unsigned char bits);
#pragma aux hline_x_bits_stores parm [eax] modify exact [];
void hline_x_bits_stores(unsigned char bits)
{
    machxbits1[2] = bits;
    machxbits2[2] = bits;
    machxbits3[2] = bits;
}

extern volatile unsigned char hxsiz1[], hxsiz2[], hxsiz3[], machnegxbits1[];
extern volatile unsigned char hysiz1[], hysiz2[], hysiz3[];
extern volatile unsigned char hmach3a[], hmach3b[], hmach3c[], hmach3d[];
extern volatile unsigned char hoffs1[], hoffs2[], hoffs3[], hoffs4[];
extern volatile unsigned char hoffs5[], hoffs6[], hoffs7[];

void hline_dimension_stores(unsigned char negative_x_bits,
                            unsigned char y_bits, unsigned long texture_offset);
#pragma aux hline_dimension_stores parm [eax] [ebx] [ecx] modify exact [];
void hline_dimension_stores(unsigned char negative_x_bits,
                            unsigned char y_bits, unsigned long texture_offset)
{
    hxsiz1[2] = negative_x_bits;
    hxsiz2[2] = negative_x_bits;
    hxsiz3[2] = negative_x_bits;
    machnegxbits1[2] = negative_x_bits;
    hysiz1[3] = y_bits;
    hysiz2[3] = y_bits;
    hysiz3[3] = y_bits;
    hmach3a[2] = y_bits;
    hmach3b[2] = y_bits;
    hmach3c[2] = y_bits;
    hmach3d[2] = y_bits;
    *(volatile unsigned long *)(hoffs1 + 2) = texture_offset;
    *(volatile unsigned long *)(hoffs2 + 2) = texture_offset;
    *(volatile unsigned long *)(hoffs3 + 2) = texture_offset;
    *(volatile unsigned long *)(hoffs4 + 2) = texture_offset;
    *(volatile unsigned long *)(hoffs5 + 2) = texture_offset;
    *(volatile unsigned long *)(hoffs6 + 2) = texture_offset;
    *(volatile unsigned long *)(hoffs7 + 2) = texture_offset;
}

extern volatile unsigned char hmach2a[], hmach2b[], hmach2c[], hmach2d[];
void hline_mask_stores(unsigned long mask);
#pragma aux hline_mask_stores parm [edx] modify exact [];
void hline_mask_stores(unsigned long mask)
{
    *(volatile unsigned long *)(hmach2a + 1) = mask;
    *(volatile unsigned long *)(hmach2b + 1) = mask;
    *(volatile unsigned long *)(hmach2c + 1) = mask;
    *(volatile unsigned long *)(hmach2d + 1) = mask;
}
