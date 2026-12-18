/* Read a VGA palette component and append its expanded value to the PCX buffer.
 * The VGA data port requires a hardware input instruction. */
extern unsigned char capture_buffer[];
extern unsigned capture_cursor(void);
#pragma aux capture_cursor = "" value [edi] modify exact [];
extern unsigned advance_capture_cursor(unsigned);
#pragma aux advance_capture_cursor = "" parm [edi] value [edi] modify exact [];
extern unsigned char read_vga_palette(unsigned);
#pragma aux read_vga_palette = "in al,dx" parm [edx] value [al] modify exact [eax];

void capture_vga_palette_byte(void);
#pragma aux capture_vga_palette_byte aborts modify exact [eax edx edi];
void capture_vga_palette_byte(void)
{
    unsigned char component = read_vga_palette(0x3c9);
    advance_capture_cursor(capture_cursor() + 1);
    capture_buffer[capture_cursor() - 1] = component << 2;
}
