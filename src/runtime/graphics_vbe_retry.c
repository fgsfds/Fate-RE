/* Set a VBE mode, retrying with the alternate window flag. */
extern unsigned char graphics_bank_shift;
extern unsigned short video_bios(int, int, int, int);
#pragma aux video_bios = "push bp" "int 10h" "pop bp" parm [eax] [edx] [ecx] [ebx] value [ax] modify exact [eax ebx ecx edx];
extern int incoming_vbe_mode(void);
#pragma aux incoming_vbe_mode = value [edx] modify exact [];
int set_vbe_mode_retry(int mode);
#pragma aux set_vbe_mode_retry parm [esi] modify exact [eax ebx ecx edx];
int set_vbe_mode_retry(int mode)
{
    unsigned short result;
    result = video_bios(0x4f02, 0, 0, incoming_vbe_mode());
    if (result != 0x4f) {
        result = video_bios(0x4f02, 0, 0, mode + 0x100);
        if (result != 0x4f)
            return 0;
    }
    graphics_bank_shift = (short)mode == 0x104 ? 0x10 : 0xff;
    return 1;
}

