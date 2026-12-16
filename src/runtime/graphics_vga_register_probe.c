/* Probe the VGA CRTC and bank registers, restoring the bank register. */
extern unsigned read_graphics_port(unsigned port);
#pragma aux read_graphics_port = "sub eax,eax" "in al,dx" parm [edx] value [eax] modify exact [eax];
extern void write_graphics_port(unsigned port, unsigned char value);
#pragma aux write_graphics_port = "out dx,al" parm [edx] [al] modify exact [];
int probe_vga_registers(void);
#pragma aux probe_vga_registers value [eax] modify exact [eax ebx ecx edx];
int probe_vga_registers(void)
{
    unsigned short id;
    unsigned previous, value;
    unsigned char matched;
    write_graphics_port(0x3d4, 0x38);
    write_graphics_port(0x3d5, 0x48);
    write_graphics_port(0x3d4, 0x30);
    id = read_graphics_port(0x3d5) >> 4;
    if (id == 8 || id == 9 || id == 10)
        return 11;
    previous = read_graphics_port(0x3cd);
    write_graphics_port(0x3cd, 0x55);
    matched = 0;
    if (read_graphics_port(0x3cd) == 0x55) {
        write_graphics_port(0x3cd, 0xaa);
        if (read_graphics_port(0x3cd) == 0xaa)
            matched = 1;
    }
    write_graphics_port(0x3cd, previous);
    if (!matched)
        return 0;
    write_graphics_port(0x3d4, 0x33);
    value = read_graphics_port(0x3d5);
    write_graphics_port(0x3d5, 5);
    id = read_graphics_port(0x3d5);
    write_graphics_port(0x3d5, value);
    if (id == 5)
        return 6;
    return 5;
}
