/* Raw descriptor output. Adapted from Deer-RE's qwrit.c and rtwrite.h.
 * See docs/EXACT-BUILD.md for the source revisions and ABI differences. */
enum { MODE_APPEND = 0x80 };

extern unsigned get_io_mode(int);
extern int set_dos_errno(unsigned);
extern void set_errno(int);
#pragma aux set_errno modify exact [eax];

/* DOS returns a carry flag and either a count or a DX:AX position.
 * Rotate carry into the sign bit, then join the seek result in EDX. */
extern unsigned long dos_seek(int, unsigned, unsigned);
#pragma aux dos_seek = "int 21h" "rcl dx,1" "ror dx,1" parm [ebx] [edx] [ecx] value [edx] modify exact [eax edx];
extern long dos_write(unsigned char, int, const void *, unsigned);
#pragma aux dos_write = "int 21h" "rcl eax,1" "ror eax,1" parm [ah] [ebx] [edx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern unsigned short low_ax(void);
#pragma aux low_ax = value [ax] modify exact [];
extern long position_with_low(unsigned short);
#pragma aux position_with_low = parm [dx] value [edx] modify exact [];
/* DX retains the low error word through the signed test. */
extern unsigned short seek_error(void);
#pragma aux seek_error = value [dx] modify exact [];

/* Empty register constraints preserve the DOS argument and result order. */
extern void set_origin(unsigned char);
#pragma aux set_origin = parm [al] modify exact [];
extern void set_function(unsigned char);
#pragma aux set_function = parm [ah] modify exact [];
extern int handle_in_ebx(int);
#pragma aux handle_in_ebx = parm [ebx] value [ebx] modify exact [];
extern unsigned offset_in_edx(unsigned);
#pragma aux offset_in_edx = parm [edx] value [edx] modify exact [];
extern const void *buffer_in_edx(const void *);
#pragma aux buffer_in_edx = parm [edx] value [edx] modify exact [];
extern unsigned count_in_ecx(unsigned);
#pragma aux count_in_ecx = parm [ecx] value [ecx] modify exact [eax];
extern long in_esi(long);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];
extern void keep_status(long);
#pragma aux keep_status = parm [edi] modify exact [];

long write_stream_descriptor(int fd, const void *buffer, unsigned count)
{
    long status, written;
    long saved;

    if (get_io_mode(fd) & MODE_APPEND) {
        unsigned offset;
        int handle;

        set_origin(2);
        handle = handle_in_ebx(fd);
        offset = offset_in_edx(0);
        set_function(0x42);
        offset = offset_in_edx(offset);
        offset_in_edx(dos_seek(handle, offset, offset >> 16) << 16);
        status = position_with_low(low_ax());
        keep_status(status);
        if (status < 0)
            return set_dos_errno(seek_error());
    }

    buffer = buffer_in_edx(buffer);
    fd = handle_in_ebx(fd);
    count = count_in_ecx(count);
    status = dos_write(0x40, fd, buffer, count);
    /* Preserve the low DOS error word independently of the return count. */
    saved = in_esi(status);
    keep_status(status);
    written = status;
    if (written < 0)
        return set_dos_errno((unsigned short)saved);
    if (written != count)
        set_errno(12);
    return written;
}
