/* Probe the VGA CRTC and bank registers, restoring the bank register. */
extern unsigned inp(unsigned port);
extern unsigned outp(unsigned port, unsigned value);
#pragma intrinsic(inp)
#pragma intrinsic(outp)

int probe_vga_registers(void);
#pragma aux probe_vga_registers value [eax] modify exact [eax ebx ecx edx];
int probe_vga_registers(void)
{
    unsigned short id;
    unsigned previous, value;
    unsigned char matched;
    outp(0x3d4, 0x38);
    outp(0x3d5, 0x48);
    outp(0x3d4, 0x30);
    id = inp(0x3d5) >> 4;
    if (id == 8 || id == 9 || id == 10)
        return 11;
    previous = inp(0x3cd);
    outp(0x3cd, 0x55);
    matched = 0;
    if (inp(0x3cd) == 0x55) {
        outp(0x3cd, 0xaa);
        if (inp(0x3cd) == 0xaa)
            matched = 1;
    }
    outp(0x3cd, previous);
    if (!matched)
        return 0;
    outp(0x3d4, 0x33);
    value = inp(0x3d5);
    outp(0x3d5, 5);
    id = inp(0x3d5);
    outp(0x3d5, (unsigned char)value);
    if (id == 5)
        return 6;
    return 5;
}
