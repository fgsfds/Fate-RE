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

#ifdef FREAD_BUFFER_CONTEXT
extern unsigned zero_in_esi(unsigned);
#pragma aux zero_in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned char mode_in_dl(unsigned char);
#pragma aux mode_in_dl = "" parm [dl] value [dl] modify exact [];
extern void release_stream_ecx(void);
#pragma aux release_stream_ecx = "" modify exact [ecx];
/* Empty ABI witness keeps the two-word frame addressable without changing it. */
extern void frame_address(void *);
#pragma aux frame_address = "" parm [eax] modify exact [eax];

extern unsigned remaining_in_eax(unsigned);
#pragma aux remaining_in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned written_in_ebx(unsigned);
#pragma aux written_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned char *source_in_ecx(unsigned char *);
#pragma aux source_in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned char *destination_in_esi(unsigned char *);
#pragma aux destination_in_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned buffered_in_edi(unsigned);
#pragma aux buffered_in_edi = "" parm [edi] value [edi] modify exact [];

#endif

unsigned read_items(unsigned char *, unsigned, unsigned, RuntimeStream *);
#ifdef FREAD_BUFFER_CONTEXT
#pragma aux read_items "fread_buffer_context_" modify exact [eax ebx ecx edx];
#else
#pragma aux read_items "fread_context_" modify exact [eax ebx ecx edx];
#endif
unsigned read_items(unsigned char *next, unsigned size, unsigned count, RuntimeStream *stream)
{
    unsigned requested;
    struct { unsigned remaining, written; } frame;
#ifdef FREAD_BUFFER_CONTEXT
    frame_address(&frame);
#endif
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
#ifdef FREAD_BUFFER_CONTEXT
        release_stream_ecx();
#endif
        allocate_stream_buffer(stream);
    }
#ifdef FREAD_BUFFER_CONTEXT
    {
        unsigned zero = zero_in_esi(0);
        unsigned char mode = mode_in_dl(stream->flags.bytes[0]);
        frame.written = zero;
        if (mode & STREAM_BINARY) {
#else
    frame.written = 0;
    if (stream->flags.bytes[0] & STREAM_BINARY) {
#endif
        frame.remaining = requested;
        for (;;) {
            unsigned chunk = (unsigned)stream->buffered;
            if (chunk) {
                if (chunk > frame.remaining)
                    chunk = frame.remaining;
#ifdef FREAD_BUFFER_CONTEXT
                {
                unsigned written = written_in_ebx(frame.written);
                unsigned remaining;
                unsigned char *source, *advanced;
                unsigned buffered;
                memcpy(next, stream->next, chunk);
                remaining = remaining_in_eax(frame.remaining);
                source = source_in_ecx(stream->next);
                advanced = destination_in_esi(next + chunk);
                written = written_in_ebx(written + chunk);
                next = advanced;
                frame.written = written;
                buffered = buffered_in_edi((unsigned)stream->buffered);
                source += chunk;
                remaining -= chunk;
                buffered -= chunk;
                stream->next = source;
                frame.remaining = remaining;
                stream->buffered = (long)buffered;
                }
#else
                memcpy(next, stream->next, chunk);
                next += chunk;
                frame.written += chunk;
                stream->next += chunk;
                frame.remaining -= chunk;
                stream->buffered = (long)((unsigned)stream->buffered - chunk);
#endif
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
#ifdef FREAD_BUFFER_CONTEXT
    }
#endif
    return frame.written / read_divisor_esi(size);
}
