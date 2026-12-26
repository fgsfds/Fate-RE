/* Based on the shared Fate-RE and Deer-RE fread reconstruction.
 * Deer-RE 83288c94, src/runtime/fread.c, supplied the register staging
 * for the intrinsic copy. Here direct reads leave the buffer cursor intact. */
#include "rtstream.h"

/* Stage destination, count and source together before loading the running
 * byte count into EBX. The compiler expands memcpy as an intrinsic. */
extern void prepare_copy(unsigned char *, unsigned, unsigned char *);
#pragma aux prepare_copy = parm [edi] [ecx] [esi] modify exact [];
extern unsigned char *copy_source(void);
#pragma aux copy_source = value [esi] modify exact [];

/* The text path holds the last byte in EAX across the CR and EOF checks. */
extern unsigned current_char(void);
#pragma aux current_char = value [eax] modify exact [];

enum {
    STREAM_READ = 1,
    STREAM_EOF = 0x10,
    STREAM_ERROR = 0x20,
    STREAM_BINARY = 0x40,
    BUFFER_LINE = 4,
    DIRECT_READ_BLOCK = 512
};

extern void set_errno(int);
#pragma aux set_errno modify exact [eax];
extern unsigned char *allocate_stream_buffer(RuntimeStream *);
#pragma aux allocate_stream_buffer modify exact [eax];
extern int read_descriptor_raw(int, void *, unsigned);
#pragma aux read_descriptor_raw modify exact [eax ebx edx];
extern long fill_buffer(RuntimeStream *);
#pragma aux fill_buffer modify exact [eax];
extern void *memcpy(void *, const void *, unsigned);
#pragma intrinsic(memcpy);

/* Only the initial request is live across the allocation call. */
extern unsigned request_in_ebx(unsigned);
#pragma aux request_in_ebx = parm [ebx] value [ebx] modify exact [];
extern unsigned current_request(void);
#pragma aux current_request = value [ebx] modify exact [];
extern unsigned char error_mode_dh(unsigned char);
#pragma aux error_mode_dh = parm [dh] value [dh] modify exact [];
extern unsigned zero_in_esi(unsigned);
#pragma aux zero_in_esi = parm [esi] value [esi] modify exact [];
extern unsigned char line_mode_in_cl(unsigned char);
#pragma aux line_mode_in_cl = parm [cl] value [cl] modify exact [];
extern unsigned char mode_in_dl(unsigned char);
#pragma aux mode_in_dl = parm [dl] value [dl] modify exact [];
extern void release_stream_ecx(void);
#pragma aux release_stream_ecx = modify exact [ecx];
extern unsigned total_in_eax(unsigned);
#pragma aux total_in_eax = parm [eax] value [eax] modify exact [];
extern unsigned written_in_ebx(unsigned);
#pragma aux written_in_ebx = parm [ebx] value [ebx] modify exact [];
extern unsigned char *source_in_ecx(unsigned char *);
#pragma aux source_in_ecx = parm [ecx] value [ecx] modify exact [];
extern unsigned char *destination_in_esi(unsigned char *);
#pragma aux destination_in_esi = parm [esi] value [esi] modify exact [];
extern unsigned buffered_in_edi(unsigned);
#pragma aux buffered_in_edi = parm [edi] value [edi] modify exact [];
extern unsigned char *text_cursor_in_edx(unsigned char *);
#pragma aux text_cursor_in_edx = parm [edx] value [edx] modify exact [];
extern unsigned available_in_ecx(unsigned);
#pragma aux available_in_ecx = parm [ecx] value [ecx] modify exact [];
extern void text_character_in_eax(unsigned);
#pragma aux text_character_in_eax = parm [eax] modify exact [];

/* The second read after a carriage return uses a separate count register. */
#define TAKE_BYTE(keep_count)                                                                  \
    do {                                                                                       \
        unsigned available = keep_count((unsigned)stream->buffered);                           \
        unsigned char *source = stream->next;                                                  \
        unsigned char *advanced;                                                               \
        available = keep_count(available - 1);                                                 \
        advanced = destination_in_esi(source + 1);                                             \
        stream->buffered = (long)available;                                                    \
        stream->next = advanced;                                                               \
        text_character_in_eax((unsigned)*source);                                              \
    } while (0)

unsigned read_items(unsigned char *, unsigned, unsigned, RuntimeStream *);
#pragma aux read_items "fread_" modify exact [eax ebx ecx edx];

unsigned read_items(unsigned char *next, unsigned size, unsigned count, RuntimeStream *stream)
{
    unsigned requested;
    struct {
        unsigned remaining, written;
    } frame;

    if (!(stream->flags.bytes[0] & STREAM_READ)) {
        unsigned char mode;
        set_errno(4);
        mode = error_mode_dh(stream->flags.bytes[0]);
        mode = error_mode_dh(mode | STREAM_ERROR);
        stream->flags.bytes[0] = mode;
        return 0;
    }
    requested = request_in_ebx(count * size);
    if (!requested)
        return current_request();
    if (!stream->buffer) {
        /* Pass the saved stream pointer after the original ECX test. */
        release_stream_ecx();
        allocate_stream_buffer(stream);
    }
    {
        unsigned zero = zero_in_esi(0);
        unsigned char mode = mode_in_dl(stream->flags.bytes[0]);
        frame.written = zero;
        if (mode & STREAM_BINARY) {
            /* Drain buffered bytes before issuing a direct DOS read. */
            frame.remaining = current_request();
            for (;;) {
                unsigned left, chunk = (unsigned)stream->buffered;
                if (chunk) {
                    if (chunk > request_in_ebx(frame.remaining))
                        chunk = frame.remaining;
                    {
                        unsigned written;
                        unsigned remaining;
                        unsigned char *source, *advanced;
                        unsigned buffered;
                        prepare_copy(next, chunk, stream->next);
                        written = written_in_ebx(frame.written);
                        memcpy(next, copy_source(), chunk);
                        remaining = frame.remaining;
                        source = source_in_ecx(stream->next);
                        advanced = destination_in_esi(next + chunk);
                        written += chunk;
                        next = advanced;
                        frame.written = written;
                        buffered = buffered_in_edi((unsigned)stream->buffered);
                        source = source_in_ecx(source + chunk);
                        remaining -= chunk;
                        buffered -= chunk;
                        stream->next = source;
                        frame.remaining = remaining;
                        stream->buffered = (long)buffered;
                    }
                }
                left = available_in_ecx(frame.remaining);
                if (!left)
                    break;
                if (left >= stream->capacity || (stream->flags.bytes[1] & BUFFER_LINE)) {
                    int received;
                    unsigned char flags = line_mode_in_cl(stream->flags.bytes[1]);
                    unsigned chunk = frame.remaining;
                    if (!(flags & BUFFER_LINE) && chunk > DIRECT_READ_BLOCK) {
                        /* Round down to 512 bytes. Watcom clears bit 8 in BH
                         * before it clears the low byte in BL. */
                        chunk = request_in_ebx(request_in_ebx(chunk) &
                                               ~(DIRECT_READ_BLOCK / 2U)) & ~0xffU;
                    }
                    received = read_descriptor_raw(stream->descriptor, next, chunk);
                    if (received == -1) {
                        stream->flags.bytes[0] |= STREAM_ERROR;
                        break;
                    }
                    if (!received) {
                        stream->flags.bytes[0] |= STREAM_EOF;
                        break;
                    }
                    next += received;
                    frame.remaining -= (unsigned)received;
                    frame.written += (unsigned)received;
                } else if (!fill_buffer(stream)) {
                    break;
                }
            }
        } else {
            unsigned char *cursor = text_cursor_in_edx(next);
            unsigned char *end = cursor + current_request();
            do {
                if (!stream->buffered && !fill_buffer(stream))
                    break;
                TAKE_BYTE(available_in_ecx);
                if (current_char() == 13) {
                    if (!stream->buffered && !fill_buffer(stream))
                        break;
                    TAKE_BYTE(buffered_in_edi);
                }
                if (current_char() == 26) {
                    stream->flags.bytes[0] |= STREAM_EOF;
                    break;
                }
                *cursor++ = (unsigned char)current_char();
                frame.written = total_in_eax(frame.written + 1);
            } while (cursor != end);
        }
    }
    return total_in_eax(frame.written) / size;
}
