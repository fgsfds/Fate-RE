/* Only guarded entry/status sections are linked. The remaining C supplies
 * the compiler frame and private context for further restoration. Early exits
 * use the original 24-byte stack cleanup and ESI/EDI/EBP restore. */
#include "rtstream.h"

enum {
    STREAM_WRITE = 0x02,
    STREAM_EOF_OR_ERROR = 0x30,
    STREAM_ERROR = 0x20,
    STREAM_BINARY = 0x40,
    BUFFER_UNBUFFERED = 0x01,
    BUFFER_LINE = 0x04,
    BUFFER_DIRTY = 0x10,
    DIRECT_WRITE_BLOCK = 512
};

extern void set_errno(int);
#pragma aux set_errno modify exact [eax];
extern unsigned char *allocate_stream_buffer(RuntimeStream *);
#pragma aux allocate_stream_buffer modify exact [eax];
extern long write(int, const void *, unsigned);
#pragma aux write modify exact [eax ebx edx];
extern int flush_stream(RuntimeStream *);
#pragma aux flush_stream modify exact [eax];
extern int fputc(int, RuntimeStream *);
#pragma aux fputc modify exact [eax edx];
extern void *memcpy(void *, const void *, unsigned);
#pragma intrinsic(memcpy);

extern unsigned request_in_ebx(unsigned value);
#pragma aux request_in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned current_request(void);
#pragma aux current_request = value [ebx] modify exact [];

unsigned write_items(const unsigned char *, unsigned, unsigned, RuntimeStream *);
#pragma aux write_items "fwrite_" modify exact [eax ebx ecx edx];
unsigned write_items(const unsigned char *next, unsigned size, unsigned count, RuntimeStream *stream)
{
    unsigned requested;
    unsigned long saved_status;
    unsigned written;

    if (!(stream->flags.bytes[0] & STREAM_WRITE)) {
        set_errno(4);
        *(volatile unsigned char *)&stream->flags.bytes[0] |= STREAM_ERROR;
        return 0;
    }

    requested = request_in_ebx(count * size);
    if (requested == 0)
        return current_request();
    if (!stream->buffer)
        allocate_stream_buffer(stream);

    saved_status = stream->flags.word & STREAM_EOF_OR_ERROR;
    written = 0;
    stream->flags.bytes[0] &= (unsigned char)~STREAM_EOF_OR_ERROR;
    if (stream->flags.bytes[0] & STREAM_BINARY) {
        unsigned remaining = requested;

        do {
            unsigned chunk;
            if (stream->buffered == 0 && remaining >= stream->capacity) {
                long result;

                chunk = remaining & ~(DIRECT_WRITE_BLOCK - 1U);
                if (chunk == 0)
                    chunk = remaining;
                result = write(stream->descriptor, next, chunk);
                if (result == -1) {
                    stream->flags.bytes[0] |= STREAM_ERROR;
                } else if ((unsigned)result != chunk) {
                    set_errno(12);
                    stream->flags.bytes[0] |= STREAM_ERROR;
                }
            } else {
                chunk = stream->capacity - (unsigned)stream->buffered;
                if (chunk > remaining)
                    chunk = remaining;
                memcpy(stream->next, next, chunk);
                stream->next += chunk;
                stream->buffered = (long)((unsigned)stream->buffered + chunk);
                stream->flags.bytes[1] |= BUFFER_DIRTY;
                /* Flush when this copy fills the stream buffer, or in line-buffered mode. */
                if ((unsigned)stream->buffered == stream->capacity || stream->flags.bytes[1] & BUFFER_LINE)
                    flush_stream(stream);
            }
            next += chunk;
            written += chunk;
            remaining -= chunk;
        } while (remaining && !(stream->flags.bytes[0] & STREAM_ERROR));
    } else {
        volatile unsigned char *buffer_mode = &stream->flags.bytes[1];
        unsigned char mode = *buffer_mode;
        int line_buffered = (mode & BUFFER_LINE) != 0;

        if (line_buffered) {
            mode &= (unsigned char)~(BUFFER_LINE | BUFFER_UNBUFFERED);
            *buffer_mode = mode;
            *buffer_mode = mode | BUFFER_UNBUFFERED;
        }
        do {
            unsigned char byte = *next++;
            fputc(byte, stream);
            if (stream->flags.bytes[0] & STREAM_EOF_OR_ERROR)
                break;
            ++written;
        } while (written != requested);
        if (line_buffered) {
            mode = *buffer_mode & (unsigned char)~(BUFFER_LINE | BUFFER_UNBUFFERED);
            *buffer_mode = mode;
            *buffer_mode = mode | BUFFER_LINE;
            flush_stream(stream);
        }
    }

    if (stream->flags.bytes[0] & STREAM_ERROR)
        written = 0;
    stream->flags.word |= saved_status;
    return written / size;
}
