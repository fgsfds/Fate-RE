extern int set_dos_errno(int);
#pragma aux set_dos_errno modify exact [eax];

/* DOS read takes the descriptor in BX, size in CX and destination in DS:EDX. */
extern int dos_read_descriptor(int, void *, unsigned, int);
#pragma aux dos_read_descriptor = "mov ah,3fh" "int 21h" "rcl eax,1" "ror eax,1" parm [eax] [edx] [ecx] [ebx] value [eax] modify exact [eax];
extern void keep_read_status(int);
#pragma aux keep_read_status = parm [edx] modify exact [];
int read_descriptor_raw(int, void *, unsigned);
#pragma aux read_descriptor_raw modify exact [eax ebx edx];
int read_descriptor_raw(int descriptor, void *buffer, unsigned size)
{
    int status = dos_read_descriptor(descriptor, buffer, size, descriptor);
    keep_read_status(status);
    if (status < 0)
        return set_dos_errno(status & 0xffff);
    return status;
}
