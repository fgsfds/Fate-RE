/* DOS descriptor output. In text mode insert CR before each newline
 * and count consumed input bytes separately from translated output. */
#include "dosmode.h"

enum { MODE_WRITE = 2, MODE_BINARY = 0x40, MODE_APPEND = 0x80,
       DOS_WRITE = 0x40, DOS_SEEK = 0x42 };

typedef union {
    volatile int value;
    unsigned short error;
} WriteStatus;

extern unsigned long get_io_mode(int);
#pragma aux get_io_mode modify exact [eax];
extern void set_errno(int);
#pragma aux set_errno modify exact [eax];
extern int set_dos_errno(int);
#pragma aux set_dos_errno modify exact [eax];
extern unsigned stackavail(void);
#pragma aux stackavail modify exact [eax];
extern void report_stack_overflow(void);
#pragma aux report_stack_overflow modify exact [eax];

/* Watcom's dynamic stack buffer stays live until the EBP epilogue.
 * Its address is saved directly to frame.buffer at EBP-8. Splitting
 * that store into a C assignment introduces an extra register move. */
extern void stack_buffer(unsigned);
#pragma aux stack_buffer = "sub esp,eax" parm nomemory [eax] modify exact nomemory [esp];
extern void save_stack_top(void);
#pragma aux save_stack_top = "mov [ebp-8],esp" modify exact [];

/* Fold DOS carry into the sign bit. The seek also returns the low
 * word in AX. Complete the signed result in EDX before testing it. */
extern int dos_write_descriptor(int, const void *, unsigned, unsigned char);
#pragma aux dos_write_descriptor = "int 21h" "rcl eax,1" "ror eax,1" parm [ebx] [edx] [ecx] [ah] value [eax] modify exact [eax ebx ecx edx];
extern unsigned dos_seek(int, unsigned, unsigned, unsigned char, unsigned char);
#pragma aux dos_seek = "int 21h" "rcl dx,1" "ror dx,1" parm [ebx] [edx] [ecx] [al] [ah] value [edx] modify exact [eax edx];
extern unsigned short low_ax(void);
#pragma aux low_ax = value [ax] modify exact [];
extern void put_dx(unsigned short);
#pragma aux put_dx = parm [dx] modify exact [];
extern long reg_edx(void);
#pragma aux reg_edx = value [edx] modify exact [];

/* Empty register constraints preserve the DOS argument order. */
extern unsigned in_eax(unsigned);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern unsigned in_ebx(unsigned);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
extern unsigned in_ecx(unsigned);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
extern unsigned in_edx(unsigned);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern unsigned in_esi(unsigned);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];
extern const void *source_in_edx(const void *);
#pragma aux source_in_edx = parm [edx] value [edx] modify exact [eax];
extern unsigned char origin_in_al(unsigned char);
#pragma aux origin_in_al = parm [al] value [al] modify exact [];
extern unsigned char in_ah(unsigned char);
#pragma aux in_ah = parm [ah] value [ah] modify exact [];

/* Only read ESI after preserve_count. The errno setter preserves it. */
extern unsigned current_esi(void);
#pragma aux current_esi = value [esi] modify exact [];
extern void preserve_count(unsigned);
#pragma aux preserve_count = parm [esi] modify exact [esi];
extern unsigned char *buffer_in_eax(unsigned char *);
#pragma aux buffer_in_eax = parm [eax] value [eax] modify exact [];
extern const unsigned char *cursor_in_edx(const unsigned char *);
#pragma aux cursor_in_edx = parm [edx] value [edx] modify exact [];
extern const unsigned char *cursor_in_ebx(const unsigned char *);
#pragma aux cursor_in_ebx = parm [ebx] value [ebx] modify exact [];
extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = parm [dl] value [dl] modify exact [];

int write(int, const unsigned char *, unsigned);
#pragma aux write modify exact [eax ebx edx];

int write(int fd, const unsigned char *source, unsigned length)
{
    struct {
        DescriptorMode mode;
        unsigned flushed;
        WriteStatus status;
        const unsigned char *cursor;
        unsigned char * volatile buffer;
        unsigned consumed;
    } frame;
    unsigned mode, prior;

    mode = get_io_mode(fd);
    prior = in_edx(mode);
    frame.mode.value = mode;
    if (!mode) {
        set_errno(4);
        return -1;
    }
    if (!(mode & MODE_WRITE)) {
        set_errno(6);
        return -1;
    }
    if (mode & MODE_APPEND) {
        int handle = in_ebx(fd);
        /* Seek to the end. The two copies of mode supply zero. */
        unsigned offset = in_edx(prior ^ mode);
        unsigned char origin = origin_in_al(2);
        unsigned char service = in_ah(DOS_SEEK);
        unsigned high = in_ecx(offset);
        int position;
        high = dos_seek(handle, offset, high >> 16, origin, service);
        in_edx(high << 16);
        put_dx(low_ax());
        position = reg_edx();
        frame.status.value = position;
        if (position < 0) {
dos_error:
            return set_dos_errno(frame.status.error);
        }
    }
    if (frame.mode.bytes[0] & MODE_BINARY) {
        int handle = in_ebx(fd);
        const void *data = source_in_edx(source);
        int result = dos_write_descriptor(handle, data, length, DOS_WRITE);
        unsigned actual = in_edx(result);
        frame.status.value = result;
        if (result < 0)
            goto dos_error;
        if (result != length) {
            set_errno(12);
            length = actual;
        }
    } else {
        unsigned available, capacity, size, used;
        unsigned char *buffer;
        unsigned zero, consumed;
        int result;
        unsigned actual;

        /* Leave 48 bytes free beyond the 128- or 512-byte buffer. */
        available = stackavail();
        if (available < 176)
            report_stack_overflow();
        capacity = 512;
        if (available < 560)
            capacity = 128;
        size = in_eax(capacity + 3);
        zero = in_edx(0);
        size = in_eax(size & ~3U);
        used = in_esi(0);
        stack_buffer(size);
        frame.consumed = zero;
        frame.flushed = zero;
        save_stack_top();
        frame.cursor = source;

        while (frame.consumed < length) {
            if (*frame.cursor == '\n') {
                buffer = frame.buffer;
                buffer[used] = '\r';
                ++used;
                buffer = buffer_in_eax(buffer);
                if (used == capacity) {
                    int handle = in_ebx(fd);
                    const void *data = source_in_edx(buffer);
                    result = dos_write_descriptor(handle, data, in_ecx(capacity), DOS_WRITE);
                    preserve_count(result);
                    frame.status.value = result;
                    if (result < 0)
                        goto dos_error;
                    if (result != capacity) {
partial:
                        set_errno(12);
                        return frame.flushed + current_esi();
                    }
                    /* Only the prefix was inserted. The LF is still
                     * pending. On a full write the count equals capacity,
                     * so their XOR resets the output cursor. */
                    consumed = in_eax(frame.consumed);
                    used = in_esi(current_esi() ^ capacity);
                    frame.flushed = consumed;
                }
            }
            {
                const unsigned char *cursor, *next;
                unsigned count;
                unsigned char byte;
                buffer = buffer_in_eax(frame.buffer);
                cursor = cursor_in_edx(frame.cursor);
                next = cursor_in_ebx(frame.cursor);
                count = in_ecx(frame.consumed);
                next = cursor_in_ebx(next + 1);
                count = in_ecx(count + 1);
                byte = in_dl(*cursor);
                frame.cursor = next;
                buffer[used] = byte;
                ++used;
                frame.consumed = count;
            }
            if (used == capacity) {
                int handle = in_ebx(fd);
                const void *data = source_in_edx(buffer);
                result = dos_write_descriptor(handle, data, in_ecx(capacity), DOS_WRITE);
                preserve_count(result);
                frame.status.value = result;
                if (result < 0)
                    goto dos_error;
                if (result != capacity)
                    goto partial;
                consumed = in_eax(frame.consumed);
                used = in_esi(current_esi() ^ capacity);
                frame.flushed = consumed;
            }
        }
        if (used) {
            int handle = in_ebx(fd);
            const void *data = source_in_edx(frame.buffer);
            result = dos_write_descriptor(handle, data, in_ecx(used), DOS_WRITE);
            actual = in_edx(result);
            frame.status.value = result;
            if (result < 0)
                goto dos_error;
            if (result != used) {
                set_errno(12);
                return frame.flushed + actual;
            }
        }
    }
    return length;
}
