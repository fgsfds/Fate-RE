/* Raw descriptor input. Adapted from Deer-RE's qread.c.
 * See docs/EXACT-BUILD.md for the source revision and error path. */
extern int set_dos_errno(unsigned);
#pragma aux set_dos_errno modify exact [eax];

/* Rotate the DOS carry flag into bit 31, preserving the low error word. */
extern int dos_read(unsigned char, int, void *, unsigned);
#pragma aux dos_read = "int 21h" "rcl eax,1" "ror eax,1" parm [ah] [ebx] [edx] [ecx] value [eax] modify exact [eax];

extern void keep_read_status(int);
#pragma aux keep_read_status = parm [edx] modify exact [];

int read_descriptor_raw(int handle, void *buffer, unsigned count)
{
    int status = dos_read(0x3f, handle, buffer, count);
    keep_read_status(status);
    if (status < 0)
        return set_dos_errno(status & 0xffff);
    return status;
}
