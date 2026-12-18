/* Upload 256 RGB triples to the VGA DAC. The port and string I/O instructions
   retain the original register contract. */
/* The conservative clobbers keep the port and count loads in original order. */
extern unsigned zero_palette_index(unsigned value);
#pragma aux zero_palette_index = "" parm [eax] value [eax] modify exact [edx];
extern void output_palette_index(unsigned value, unsigned port);
#pragma aux output_palette_index = "out dx,al" parm [eax] [edx] modify exact [ecx];
extern void write_rgb(unsigned char *source, unsigned port);
/* E2 F8 loops back over the six bytes of RGB port output. */
#pragma aux write_rgb = "mov cx,100h" "lodsb" "out dx,al" "lodsb" "out dx,al" "lodsb" "out dx,al" "db 0e2h,0f8h" "cld" parm [esi] [edx] modify exact [eax ecx edx esi];

void write_vga_palette(unsigned char *source);
#pragma aux write_vga_palette parm [esi] modify exact [eax ecx edx esi];
void write_vga_palette(unsigned char *source)
{
    unsigned index = zero_palette_index(0);
    output_palette_index(index, 0x3c8);
    write_rgb(source, 0x3c9);
}
