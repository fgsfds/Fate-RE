/* DOS descriptor creation, access and translation modes. */
#include "dosmode.h"

enum { ACCESS_MASK = 3, APPEND = 0x10, CREATE = 0x20, TRUNCATE = 0x40,
       NO_INHERIT = 0x80, BINARY = 0x200, EXCLUSIVE = 0x400,
       DOS_MISSING = 2, ALREADY_EXISTS = 7 };

typedef union {
    int value;
    unsigned short low;
    unsigned char bytes[4];
} DosResult;

extern unsigned file_creation_mask;
extern unsigned default_file_mode;
extern unsigned get_io_mode(int);
#pragma aux get_io_mode modify exact [eax ecx];
extern void set_io_mode(int, unsigned);
#pragma aux set_io_mode modify exact [eax];
extern int isatty(int);
#pragma aux isatty modify exact [eax];
extern void set_errno(int);
#pragma aux set_errno modify exact [eax];
extern int set_dos_errno(unsigned);
#pragma aux set_dos_errno modify exact [eax];

/* Preserve the DOS carry flag as the sign bit of each result. */
extern int dos_open(unsigned char, const char *, unsigned char);
#pragma aux dos_open = "int 21h" "rcl eax,1" "ror eax,1" parm [al] [edx] [ah] value [eax] modify exact [eax];
extern int dos_close(int, unsigned char);
#pragma aux dos_close = "int 21h" "rcl eax,1" "ror eax,1" parm [ebx] [ah] value [eax] modify exact [eax];
extern int dos_truncate(void *, int, unsigned, unsigned char);
#pragma aux dos_truncate = "int 21h" "rcl eax,1" "ror eax,1" parm [edx] [ebx] [ecx] [ah] value [eax] modify exact [eax ebx];
extern int dos_create(const char *, unsigned, unsigned char);
#pragma aux dos_create = "int 21h" "rcl eax,1" "ror eax,1" parm [edx] [ecx] [ah] value [eax] modify exact [eax edx];

/* Select DOS IOCTL query without changing the flags. */
extern unsigned char get_request(void);
#pragma aux get_request = "mov al,0" value [al] modify exact [al ah];
extern int get_device_info(int, unsigned char, unsigned char);
#pragma aux get_device_info = "int 21h" "rcl edx,1" "ror edx,1" parm [ebx] [al] [ah] value [edx] modify exact [eax ebx ecx edx];
extern int set_device_info(int, unsigned, unsigned char, unsigned char);
#pragma aux set_device_info = "int 21h" "rcl edx,1" "ror edx,1" parm [ebx] [edx] [al] [ah] value [edx] modify exact [eax ebx ecx edx];

/* The empty pragmas constrain register assignment without emitting code.
 * The creation result must survive subsequent close and reopen requests. */
extern unsigned binary_mode_in_eax(unsigned);
#pragma aux binary_mode_in_eax = parm [eax] value [eax] modify exact [];
extern unsigned char translate_in_bl(unsigned char);
#pragma aux translate_in_bl = parm [bl] value [bl] modify exact [];
extern unsigned char access_in_al(unsigned char);
#pragma aux access_in_al = parm [al] value [al] modify exact [];
extern unsigned char share_in_ch(unsigned char);
#pragma aux share_in_ch = parm [ch] value [ch] modify exact [];
extern const char *open_path(const char *);
#pragma aux open_path = parm [edx] value [edx] modify exact [edi];
extern int first_handle(int);
#pragma aux first_handle = parm [edi] value [edi] modify exact [ah];
extern const char *path_in_edx(const char *);
#pragma aux path_in_edx = parm [edx] value [edx] modify exact [];
extern int handle_in_ebx(int);
#pragma aux handle_in_ebx = parm [ebx] value [ebx] modify exact [ah];
extern unsigned attr_in_ecx(unsigned);
#pragma aux attr_in_ecx = parm [ecx] value [ecx] modify exact [ah];
extern void *prepare_truncate(void *, int, unsigned);
#pragma aux prepare_truncate = parm [edx] [ebx] [ecx] value [edx] modify exact [ah];

extern void finish_create(int);
#pragma aux finish_create = parm [eax] modify exact [eax];
extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = parm [dl] value [dl] modify exact [];
/* IOCTL set uses only DX. Its high byte is always zero. */
extern unsigned device_word(unsigned char);
#pragma aux device_word = "mov dh,0" parm [dl] value [edx] modify exact [eax dh];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = parm [al] value [al] modify exact [];
extern unsigned in_eax(unsigned);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern unsigned in_ebx(unsigned);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [eax];

int sopen(const char *, int, int, ...);
#pragma aux sopen parm caller [] modify exact [eax];
extern const int *mode_cursor_in_eax(const int *);
#pragma aux mode_cursor_in_eax = parm [eax] value [eax] modify exact [];
extern int open_flags_in_edx(int);
#pragma aux open_flags_in_edx = parm [edx] value [edx] modify exact [];
extern const char *open_path_in_ebx(const char *);
#pragma aux open_path_in_ebx = parm [ebx] value [ebx] modify exact [];

extern int open_mode_in_eax(int);
#pragma aux open_mode_in_eax = parm [eax] value [eax] modify exact [];

int open(const char *, int, ...);
#pragma aux open parm caller [] modify exact [eax];
int open(const char *path, int flags, ...)
{
    /* Forward the Watcom stack slot. sopen uses the mode only for creation. */
    const int *cursor = mode_cursor_in_eax(&flags + 1);
    cursor = mode_cursor_in_eax(cursor + 1);
    return sopen(open_path_in_ebx(path), open_flags_in_edx(flags), 0, open_mode_in_eax(cursor[-1]));
}

int sopen(const char *path, int flags, int share, ...)
{
    struct {
        volatile DescriptorMode access;
        DosResult result;
        unsigned char empty;
    } frame;
    int handle;
    unsigned mode;

    while (*path == ' ')
        ++path;
    frame.access.value = flags & (NO_INHERIT | ACCESS_MASK);
    {
        unsigned char access = access_in_al(frame.access.bytes[0] | share);
        const char *name = open_path(path);
        handle = first_handle(-1);
        frame.result.value = dos_open(access, name, 0x3d);
    }
    if (frame.result.value >= 0)
        handle = frame.result.low;

    /* Device handles bypass the existing-file checks. DOS truncates a
     * regular file at the current position on a zero-length write. */
    if ((flags & ACCESS_MASK) && handle != -1 && !isatty(handle)) {
        if (flags & EXCLUSIVE) {
            dos_close(handle_in_ebx(handle), 0x3e);
            set_errno(ALREADY_EXISTS);
            return -1;
        }
        if (flags & TRUNCATE) {
            void *empty = prepare_truncate(&frame.empty, handle, 0);
            frame.result.value = dos_truncate(empty, handle, 0, 0x40);
            if (frame.result.value < 0) {
                dos_close(handle_in_ebx(handle), 0x3e);
                return set_dos_errno(frame.result.low);
            }
        }
    }

    /* Create only on a missing file. Close the temporary handle so the
     * requested access and sharing bits apply on the second open. */
    if (handle == -1) {
        const int *cursor;
        int requested;
        unsigned attr;

        if (!(flags & CREATE) || frame.result.low != DOS_MISSING)
            return set_dos_errno(frame.result.low);
        cursor = mode_cursor_in_eax(&share + 1);
        cursor = mode_cursor_in_eax(cursor + 1);
        requested = cursor[-1];
        if (!requested)
            requested = 0x180;
        /* This runtime toggles the requested bits with the creation mask. */
        requested ^= file_creation_mask;
        attr = 0;
        if (!(requested & 0x80))
            attr = attr_in_ecx(1);
        path_in_edx(path);
        frame.result.value = dos_create(path, attr_in_ecx(attr & 0xff), 0x3c);
        if (frame.result.value < 0)
            return set_dos_errno(frame.result.low);
        finish_create(frame.result.value);
        frame.result.value = dos_close(handle_in_ebx(frame.result.value), 0x3e);
        if (frame.result.value < 0)
            return set_dos_errno(frame.result.low);
        {
            unsigned char access = access_in_al(frame.access.bytes[0]);
            unsigned char deny = share_in_ch(share);
            const char *name = path_in_edx(path);
            frame.result.value = dos_open(access_in_al(access | deny), name, 0x3d);
        }
        if (frame.result.value < 0)
            return set_dos_errno(frame.result.low);
        handle = frame.result.low;
    }

    /* Keep the runtime status bits and publish the selected translation. */
    mode = get_io_mode(handle) & 0xffffff3cUL;
    if (isatty(handle))
        mode |= 0x2000;
    frame.access.bytes[0] &= 0x7f;
    if (frame.access.value == 2)
        mode |= 3;
    if (frame.access.value == 0)
        mode |= 1;
    if (frame.access.value == 1)
        mode |= 2;
    if (flags & APPEND)
        mode |= 0x80;
    {
        unsigned binmode = binary_mode_in_eax(mode);
        unsigned char translation = translate_in_bl(((unsigned char *)&flags)[1]);
        binmode = binary_mode_in_eax(binmode | 0x40);
        if (translation & 3) {
            if (translation & 2)
                mode = binmode;
        } else if (default_file_mode == BINARY) {
            mode = binmode;
        }
    }
    set_io_mode(handle, mode);
    return handle;
}

int __set_binary(int handle);
#pragma aux __set_binary modify exact [eax];
int __set_binary(int handle)
{
    DosResult result;
    DescriptorMode mode;

    mode.value = in_ebx(in_eax(get_io_mode(handle) | 0x40));
    in_eax(handle);
    set_io_mode(handle, mode.value);
    if (mode.bytes[1] & 0x20) {
        unsigned char bits;
        unsigned word;
        int descriptor = handle_in_ebx(handle);
        result.value = get_device_info(descriptor, get_request(), 0x44);
        if (result.value < 0)
            return set_dos_errno(result.low);
        bits = in_dl(result.bytes[0]);
        descriptor = handle_in_ebx(handle);
        word = device_word(bits | 0x20);
        result.value = set_device_info(descriptor, word, in_al(1), 0x44);
        if (result.value < 0)
            return set_dos_errno(result.low);
    }
    return 0;
}
