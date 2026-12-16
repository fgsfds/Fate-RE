/* Set the BIOS mode and verify the reported mode number. */
extern unsigned short graphics_bios(int, int, int, int);
#pragma aux graphics_bios = "push bp" "int 10h" "pop bp" parm [eax] [edx] [ecx] [ebx] value [ax] modify exact [eax ebx ecx edx];
int check_extended_mode(int mode);
#pragma aux check_extended_mode parm [esi] modify exact [eax ebx ecx edx];
int check_extended_mode(int mode)
{
    short current;
    graphics_bios(mode, 0, 0, 0);
    current = graphics_bios(0xf00, 0, 0, 0);
    current = (unsigned char)current & 0x7f;
    if (current != (short)mode)
        return 0;
    return 1;
}
