#include "rtstream.h"

enum { STREAM_READ=1, STREAM_EOF=0x10, STREAM_ERROR=0x20, STREAM_BINARY=0x40,
       BUFFER_LINE=4, DIRECT_READ_BLOCK=512 };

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
extern unsigned request_in_ebx(unsigned);
#pragma aux request_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned current_request(void);
#pragma aux current_request = value [ebx] modify exact [];
extern unsigned char error_mode_dh(unsigned char);
#pragma aux error_mode_dh = "" parm [dh] value [dh] modify exact [];
extern unsigned read_divisor_esi(unsigned);
#pragma aux read_divisor_esi = "" parm [esi] value [esi] modify exact [];

#define TAKE_BYTE(result) do { \
    unsigned buffered = (unsigned)stream->buffered; \
    unsigned char *source = stream->next; \
    --buffered; \
    stream->buffered = (long)buffered; \
    stream->next = source + 1; \
    result = (unsigned)*source; \
} while (0)

unsigned read_items(unsigned char *, unsigned, unsigned, RuntimeStream *);
#pragma aux read_items "fread_context_" modify exact [eax ebx ecx edx];
unsigned read_items(unsigned char *next, unsigned size, unsigned count, RuntimeStream *stream)
{
    unsigned requested;
    struct { unsigned remaining, written; } frame;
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
    if (!stream->buffer)
        allocate_stream_buffer(stream);
    frame.written = 0;
    if (stream->flags.bytes[0] & STREAM_BINARY) {
        frame.remaining = requested;
        for (;;) {
            unsigned chunk = (unsigned)stream->buffered;
            if (chunk) {
                if (chunk > frame.remaining)
                    chunk = frame.remaining;
                memcpy(next, stream->next, chunk);
                next += chunk;
                frame.written += chunk;
                stream->next += chunk;
                frame.remaining -= chunk;
                stream->buffered = (long)((unsigned)stream->buffered - chunk);
            }
            if (!frame.remaining)
                break;
            if (frame.remaining >= stream->capacity || (stream->flags.bytes[1] & BUFFER_LINE)) {
                int received;
                unsigned chunk = frame.remaining;
                if (!(stream->flags.bytes[1] & BUFFER_LINE) && chunk > DIRECT_READ_BLOCK)
                    chunk &= ~(DIRECT_READ_BLOCK - 1U);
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
        unsigned char *end = next + requested;
        do {
            unsigned character;
            if (!stream->buffered && !fill_buffer(stream))
                break;
            TAKE_BYTE(character);
            if (character == 13) {
                if (!stream->buffered && !fill_buffer(stream))
                    break;
                TAKE_BYTE(character);
            }
            if (character == 26) {
                stream->flags.bytes[0] |= STREAM_EOF;
                break;
            }
            *next++ = (unsigned char)character;
            ++frame.written;
        } while (next != end);
    }
    return frame.written / read_divisor_esi(size);
}
