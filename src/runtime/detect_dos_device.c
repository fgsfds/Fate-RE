/* DOS ioctl 4400h returns the device flags in DX. */
extern int dos_device_flags(int, int);
#pragma aux dos_device_flags = "mov al,0" "mov ah,44h" "int 21h" "rcl edx,1" "ror edx,1" parm [eax] [ebx] value [edx] modify exact [eax ecx edx];
int isatty(int);
#pragma aux isatty parm routine [eax] modify exact [eax];
int isatty(int descriptor)
{
    return (dos_device_flags(descriptor, descriptor) & 0x80) != 0;
}
