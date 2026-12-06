extern void copy_vesa_mode_list(const volatile short *source, short *destination);
#pragma aux copy_vesa_mode_list parm routine [eax] [edx] modify exact [eax ebx edx];

void copy_vesa_mode_list(const volatile short *source, short *destination)
{
    short mode;

    while (*source != -1) {
        mode = *source;
        *destination = mode;
        ++source;
        ++destination;
    }
    *destination = -1;
}
