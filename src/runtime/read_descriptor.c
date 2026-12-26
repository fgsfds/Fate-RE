/* DOS descriptor input. Read text in place, dropping CR and stopping
 * after the first DOS end-of-file marker. */
#include "dosmode.h"

enum {
    MODE_READ = 1,
    MODE_BINARY = 0x40,
    MODE_DEVICE_HIGH = 0x20,
    DOS_READ = 0x3f,
    DOS_EOF = 0x1a
};

extern unsigned long get_io_mode(int);
#pragma aux get_io_mode modify exact [eax];
extern void set_errno(int);
#pragma aux set_errno modify exact [eax];
extern int set_dos_errno(int);
#pragma aux set_dos_errno modify exact [eax];
extern long lseek(int, long, int);
#pragma aux lseek modify exact [eax ebx edx];

/* DOS returns CF and the result in EAX. Rotate CF into bit 31 so a
 * signed test selects the error path. Preserve the low word for errno. */
extern int dos_read_descriptor(int, unsigned char *, unsigned, unsigned char);
#pragma aux dos_read_descriptor = "int 21h" "rcl eax,1" "ror eax,1" parm [ebx] [edx] [ecx] [ah] value [eax] modify exact [eax edx];

/* Empty register constraints keep the original DOS argument order.
 * At the text EOF seek the received count takes over the buffer's EBP. */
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
extern unsigned char in_bl(unsigned char);
#pragma aux in_bl = parm [bl] value [bl] modify exact [];
extern unsigned char in_ah(unsigned char);
#pragma aux in_ah = parm [ah] value [ah] modify exact [];
extern unsigned seek_offset(unsigned);
#pragma aux seek_offset = parm [edx] value [edx] modify exact [eax ebx ecx];
extern unsigned char *target_in_edx(unsigned char *);
#pragma aux target_in_edx = parm [edx] value [edx] modify exact [eax];
extern unsigned char *cursor_in_eax(unsigned char *);
#pragma aux cursor_in_eax = parm [eax] value [eax] modify exact [];
extern unsigned char *limit_in_ecx(unsigned char *);
#pragma aux limit_in_ecx = parm [ecx] value [ecx] modify exact [];

int read(int, unsigned char *, unsigned);
#pragma aux read modify exact [eax ebx edx];

int read(int fd, unsigned char *destination, unsigned length)
{
    struct {
        unsigned remaining, count;
        DescriptorMode mode;
        volatile int received;
        unsigned char *limit;
    } frame;
    unsigned mode, prior;

    mode = get_io_mode(fd);
    prior = in_edx(mode);
    frame.mode.value = mode;
    if (!mode) {
        set_errno(4);
        return -1;
    }
    if (!(mode & MODE_READ)) {
        set_errno(6);
        return -1;
    }
    if (mode & MODE_BINARY) {
        int handle = in_ebx(fd);
        int result = dos_read_descriptor(handle, target_in_edx(destination), length, DOS_READ);
        unsigned status = in_esi(result);
        frame.count = result;
        if (result < 0)
            return set_dos_errno((unsigned short)status);
    } else {
        unsigned char *buffer = destination;
        unsigned remaining;
        /* Watcom clears the running count by XORing the two mode copies. */
        unsigned zero = in_edx(prior ^ mode);
        frame.remaining = length;
        frame.count = zero;
        do {
            unsigned copied, total, index, status;
            unsigned char *cursor, *limit;
            unsigned char device;
            int result;
            int handle = in_ebx(fd);

            result = dos_read_descriptor(handle, target_in_edx(buffer), frame.remaining, DOS_READ);
            status = in_ebx(result);
            frame.received = status;
            if (result < 0)
                return set_dos_errno((unsigned short)status);
            if (!result)
                break;

            total = in_esi(frame.count);
            cursor = cursor_in_eax(buffer);
            index = 0;
            limit = limit_in_ecx(buffer + status);
            copied = 0;
            frame.limit = limit;
            goto check_byte;
translate_byte:
            {
                unsigned char c = in_bl(*cursor);
                if (c == DOS_EOF) {
                    /* Leave the descriptor just past ^Z. Bytes consumed by
                     * the DOS read beyond that position are still unread. */
                    unsigned received = frame.received;
                    unsigned offset = seek_offset(index);
                    int descriptor = in_eax(fd);
                    offset -= received;
                    lseek(descriptor, (long)(offset + 1), 1);
                    return total;
                }
                if (c != '\r') {
                    ++total;
                    buffer[copied++] = *cursor;
                }
                ++cursor;
                ++index;
            }
check_byte:
            if (cursor < frame.limit)
                goto translate_byte;

            remaining = frame.remaining;
            device = in_ah(frame.mode.bytes[1]);
            frame.count = total;
            remaining = in_ecx(remaining - copied);
            buffer += copied;
            frame.remaining = remaining;
            if (device & MODE_DEVICE_HIGH)
                break;
        } while (remaining);
    }
    return frame.count;
}
