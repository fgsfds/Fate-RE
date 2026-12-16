/* Check the two legacy display BIOS signatures. */
extern unsigned short bios_result_bx(int, int, int, int);
#pragma aux bios_result_bx = "push bp" "int 10h" "pop bp" parm [eax] [edx] [ecx] [ebx] value [bx] modify exact [eax ebx ecx edx];
extern unsigned short bios_result_ax(int, int, int, int);
#pragma aux bios_result_ax = "push bp" "int 10h" "pop bp" parm [eax] [edx] [ecx] [ebx] value [ax] modify exact [eax ebx ecx edx];
int detect_legacy_video_bios(void);
#pragma aux detect_legacy_video_bios value [eax] modify exact [eax ebx ecx edx];
int detect_legacy_video_bios(void)
{
    if (bios_result_bx(0x6f00, 0, 0, 0) == 0x5637)
        return 2;
    if ((bios_result_ax(0x5f00, 0, 0, 0) & 0xff) == 0x5f)
        return 9;
    return 0;
}
