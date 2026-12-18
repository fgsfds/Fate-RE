/* Select VGA palette index zero and initialize the capture loop index.
 * The port write is a hardware operation. Reserve ECX across it so the
 * compiler initializes the loop index after the write. */
extern void write_vga_index(unsigned port, unsigned index);
#pragma aux write_vga_index = "out dx,al" parm [edx] [eax] modify exact [ecx];
extern void set_palette_index(unsigned);
#pragma aux set_palette_index = "" parm [ecx] modify exact [ecx];

void capture_vga_palette_start(void);
#pragma aux capture_vga_palette_start aborts modify exact [eax ecx edx];
void capture_vga_palette_start(void)
{
    write_vga_index(0x3c7, 0);
    set_palette_index(0);
}
