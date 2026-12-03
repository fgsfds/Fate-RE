/* Only guarded sections of the compiler contexts are linked. All use the original
 * 36-byte frame; the post/advance contexts materialize four volatile local words after
 * the size/source homes. Unselected code preserves the compiler context. */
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

#if defined(FWRITE_POST_CONTEXT) || defined(FWRITE_ADVANCE_CONTEXT)
extern unsigned post_chunk_eax(unsigned value);
#pragma aux post_chunk_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned char *post_target_esi(unsigned char *value);
#pragma aux post_target_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned post_count_edi(unsigned value);
#pragma aux post_count_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned char post_mode_bh(unsigned char value);
#pragma aux post_mode_bh = "" parm [bh] value [bh] modify exact [];
extern unsigned post_capacity_edx(unsigned value);
#pragma aux post_capacity_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned post_count_eax(unsigned value);
#pragma aux post_count_eax = "" parm [eax] value [eax] modify exact [];

#endif

#ifdef FWRITE_ADVANCE_CONTEXT
extern const unsigned char *advance_source_esi(const unsigned char *value);
#pragma aux advance_source_esi = "" parm [esi] value [esi] modify exact [];
#endif

unsigned write_items(const unsigned char *, unsigned, unsigned, RuntimeStream *);
#ifdef FWRITE_ADVANCE_CONTEXT
#pragma aux write_items "fwrite_advance_context_" modify exact [eax ebx ecx edx];
#elif defined(FWRITE_POST_CONTEXT)
#pragma aux write_items "fwrite_post_context_" modify exact [eax ebx ecx edx];
#else
#pragma aux write_items "fwrite_" modify exact [eax ebx ecx edx];
#endif
unsigned write_items(const unsigned char *next, unsigned size, unsigned count, RuntimeStream *stream)
{
    unsigned requested;
#if defined(FWRITE_POST_CONTEXT) || defined(FWRITE_ADVANCE_CONTEXT)
    volatile
#endif
    struct {
        unsigned long saved_status;
        unsigned written;
        unsigned remaining;
        unsigned chunk;
    } frame;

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

    frame.saved_status = stream->flags.word & STREAM_EOF_OR_ERROR;
    frame.written = 0;
    stream->flags.bytes[0] &= (unsigned char)~STREAM_EOF_OR_ERROR;
    if (stream->flags.bytes[0] & STREAM_BINARY) {
        frame.remaining = requested;

        do {
            if (stream->buffered == 0 && frame.remaining >= stream->capacity) {
                long result;

                frame.chunk = frame.remaining & ~(DIRECT_WRITE_BLOCK - 1U);
                if (frame.chunk == 0)
                    frame.chunk = frame.remaining;
                result = write(stream->descriptor, next, frame.chunk);
                if (result == -1) {
                    stream->flags.bytes[0] |= STREAM_ERROR;
                } else if ((unsigned)result != frame.chunk) {
                    set_errno(12);
                    stream->flags.bytes[0] |= STREAM_ERROR;
                }
            } else {
                frame.chunk = stream->capacity - (unsigned)stream->buffered;
                if (frame.chunk > frame.remaining)
                    frame.chunk = frame.remaining;
                memcpy(stream->next, next, frame.chunk);
#if defined(FWRITE_POST_CONTEXT) || defined(FWRITE_ADVANCE_CONTEXT)
                {
                    unsigned delta, buffered, capacity, updated;
                    unsigned char *target;
                    unsigned char mode;
                    delta = post_chunk_eax(*(volatile unsigned *)&frame.chunk);
                    target = post_target_esi(*(unsigned char *volatile *)&stream->next);
                    buffered = post_count_edi((unsigned)stream->buffered);
                    target = post_target_esi(target + delta);
                    mode = post_mode_bh(stream->flags.bytes[1]);
                    *(unsigned char *volatile *)&stream->next = target;
                    buffered = post_count_edi(buffered + delta);
                    capacity = post_capacity_edx(*(const volatile unsigned *)&stream->capacity);
                    stream->buffered = (long)buffered;
                    mode = post_mode_bh(mode | BUFFER_DIRTY);
                    updated = post_count_eax((unsigned)*(volatile long *)&stream->buffered);
                    stream->flags.bytes[1] = mode;
                    if (updated == capacity || (mode & BUFFER_LINE))
                        flush_stream(stream);
                }
#else
                stream->next += frame.chunk;
                stream->buffered = (long)((unsigned)stream->buffered + frame.chunk);
                stream->flags.bytes[1] |= BUFFER_DIRTY;
                /* Flush when this copy fills the stream buffer, or in line-buffered mode. */
                if ((unsigned)stream->buffered == stream->capacity || stream->flags.bytes[1] & BUFFER_LINE)
                    flush_stream(stream);
#endif
            }
#ifdef FWRITE_ADVANCE_CONTEXT
            {
                unsigned delta, written, remaining;
                const unsigned char *source;

                delta = post_chunk_eax(frame.chunk);
                source = advance_source_esi(*(const unsigned char *volatile *)&next);
                written = post_count_edi(frame.written);
                remaining = post_capacity_edx(frame.remaining);
                source = advance_source_esi(source + delta);
                written = post_count_edi(written + delta);
                *(const unsigned char *volatile *)&next = source;
                frame.written = written;
                remaining = post_capacity_edx(remaining - delta);
                frame.remaining = remaining;
                if (!remaining)
                    break;
            }
        } while (!(stream->flags.bytes[0] & STREAM_ERROR));
#else
            next += frame.chunk;
            frame.written += frame.chunk;
            frame.remaining -= frame.chunk;
        } while (frame.remaining && !(stream->flags.bytes[0] & STREAM_ERROR));
#endif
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
            ++frame.written;
        } while (frame.written != requested);
        if (line_buffered) {
            mode = *buffer_mode & (unsigned char)~(BUFFER_LINE | BUFFER_UNBUFFERED);
            *buffer_mode = mode;
            *buffer_mode = mode | BUFFER_LINE;
            flush_stream(stream);
        }
    }

    if (stream->flags.bytes[0] & STREAM_ERROR)
        frame.written = 0;
    stream->flags.word |= frame.saved_status;
    return frame.written / size;
}
