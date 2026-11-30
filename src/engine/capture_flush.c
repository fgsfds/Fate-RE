/* Final PCX write and short-write cleanup. Selected phases share the capture frame. */
extern unsigned char capture_buffer[];
extern int write(int, const void *, int);
#pragma aux write parm [eax] [edx] [ebx] modify exact [eax];
extern int close(int);

#pragma aux capture_flush parm [eax] [edi] value [eax];
int capture_flush(int descriptor, int available)
{
    if (available > 0 && write(descriptor, capture_buffer, available) < available) {
        close(descriptor);
        return -1;
    }
    return 0;
}
