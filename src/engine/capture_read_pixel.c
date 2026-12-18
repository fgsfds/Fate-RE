/* Read a planar display pixel as an eight-bit capture color. */
extern unsigned capture_pixel_index(void);
#pragma aux capture_pixel_index = "" value [ecx] modify exact [];
extern long readpixel16(unsigned, unsigned);
#pragma aux readpixel16 parm [eax] [edx] value [eax] modify exact [eax ebx ecx edx esi edi];
int capture_read_pixel(void);
#pragma aux capture_read_pixel value [eax] modify exact [eax ebx ecx edx esi edi];
int capture_read_pixel(void)
{
    return (unsigned char)readpixel16(capture_pixel_index(), 0);
}
