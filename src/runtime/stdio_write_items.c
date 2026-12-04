/* Only guarded sections of the compiler contexts are linked. All use the original
 * 36-byte frame; the constrained contexts materialize four volatile local words after
 * the size/source homes. Unselected code preserves the compiler context. */
#include "rtstream.h"

#ifdef FWRITE_TEXT_LOOP_CONTEXT
#define FWRITE_TEXT_CONTEXT
#endif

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

#if defined(FWRITE_POST_CONTEXT) || defined(FWRITE_ADVANCE_CONTEXT) || defined(FWRITE_BUFFER_CONTEXT) || defined(FWRITE_TEXT_CONTEXT) || defined(FWRITE_RETURN_CONTEXT)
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

#if defined(FWRITE_ADVANCE_CONTEXT) || defined(FWRITE_TEXT_CONTEXT)
extern const unsigned char *advance_source_esi(const unsigned char *value);
#pragma aux advance_source_esi = "" parm [esi] value [esi] modify exact [];
#endif

#ifdef FWRITE_BUFFER_CONTEXT
extern unsigned buffer_free_eax(unsigned);
#pragma aux buffer_free_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned buffer_remaining_ecx(unsigned);
#pragma aux buffer_remaining_ecx = "" parm [ecx] value [ecx] modify exact [];
#endif
#ifdef FWRITE_TEXT_CONTEXT
extern unsigned char text_mode_cl(unsigned char);
#pragma aux text_mode_cl = "" parm [cl] value [cl] modify exact [];
extern unsigned char text_mode_ch(unsigned char);
#pragma aux text_mode_ch = "" parm [ch] value [ch] modify exact [];
extern unsigned char text_mode_al(unsigned char);
#pragma aux text_mode_al = "" parm [al] value [al] modify exact [];
extern unsigned text_changed_edi(unsigned);
#pragma aux text_changed_edi = "" parm [edi] value [edi] modify exact [];
#ifdef FWRITE_TEXT_LOOP_CONTEXT
extern const unsigned char *text_cursor_edx(const unsigned char *);
#pragma aux text_cursor_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned text_written_ecx(unsigned);
#pragma aux text_written_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned char text_restore_dh(unsigned char);
#pragma aux text_restore_dh = "" parm [dh] value [dh] modify exact [];
extern unsigned char text_restore_bl(unsigned char);
#pragma aux text_restore_bl = "" parm [bl] value [bl] modify exact [];
extern RuntimeStream *text_stream_eax(RuntimeStream *);
#pragma aux text_stream_eax = "" parm [eax] value [eax] modify exact [];
#endif
#endif
#ifdef FWRITE_RETURN_CONTEXT
extern unsigned return_zero_ecx(unsigned);
#pragma aux return_zero_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned return_saved_eax(unsigned);
#pragma aux return_saved_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned return_divisor_edi(unsigned);
#pragma aux return_divisor_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned return_status_esi(unsigned);
#pragma aux return_status_esi = "" parm [esi] value [esi] modify exact [];
#endif

unsigned write_items(const unsigned char *, unsigned, unsigned, RuntimeStream *);
#ifdef FWRITE_BUFFER_CONTEXT
#pragma aux write_items "fwrite_buffer_context_" modify exact [eax ebx ecx edx];
#elif defined(FWRITE_TEXT_LOOP_CONTEXT)
#pragma aux write_items "fwrite_text_loop_context_" modify exact [eax ebx ecx edx];
#elif defined(FWRITE_TEXT_CONTEXT)
#pragma aux write_items "fwrite_text_context_" modify exact [eax ebx ecx edx];
#elif defined(FWRITE_RETURN_CONTEXT)
#pragma aux write_items "fwrite_return_context_" modify exact [eax ebx ecx edx];
#elif defined(FWRITE_ADVANCE_CONTEXT)
#pragma aux write_items "fwrite_advance_context_" modify exact [eax ebx ecx edx];
#elif defined(FWRITE_POST_CONTEXT)
#pragma aux write_items "fwrite_post_context_" modify exact [eax ebx ecx edx];
#else
#pragma aux write_items "fwrite_" modify exact [eax ebx ecx edx];
#endif
unsigned write_items(const unsigned char *next, unsigned size, unsigned count, RuntimeStream *stream)
{
    unsigned requested;
#if defined(FWRITE_POST_CONTEXT) || defined(FWRITE_ADVANCE_CONTEXT) || defined(FWRITE_BUFFER_CONTEXT) || defined(FWRITE_TEXT_CONTEXT) || defined(FWRITE_RETURN_CONTEXT)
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
#ifdef FWRITE_BUFFER_CONTEXT
                unsigned free_space = buffer_free_eax(stream->capacity - (unsigned)stream->buffered);
                unsigned remaining = buffer_remaining_ecx(frame.remaining);
                frame.chunk = free_space;
                if (free_space > remaining)
                    frame.chunk = remaining;
#else
                frame.chunk = stream->capacity - (unsigned)stream->buffered;
                if (frame.chunk > frame.remaining)
                    frame.chunk = frame.remaining;
#endif
                memcpy(stream->next, next, frame.chunk);
#if defined(FWRITE_POST_CONTEXT) || defined(FWRITE_ADVANCE_CONTEXT) || defined(FWRITE_BUFFER_CONTEXT) || defined(FWRITE_TEXT_CONTEXT) || defined(FWRITE_RETURN_CONTEXT)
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
#if defined(FWRITE_ADVANCE_CONTEXT) || defined(FWRITE_TEXT_CONTEXT)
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
#ifdef FWRITE_TEXT_CONTEXT
        unsigned char mode, unbuffered;
        unsigned line_buffered;
#ifdef FWRITE_TEXT_LOOP_CONTEXT
        unsigned written;
#endif

        mode = text_mode_cl(*(volatile unsigned char *)&stream->flags.bytes[1]);
        line_buffered = text_changed_edi(0);
        if (mode & BUFFER_LINE) {
            mode = text_mode_ch(mode);
            mode = text_mode_ch(mode & (unsigned char)~(BUFFER_LINE | BUFFER_UNBUFFERED));
            unbuffered = text_mode_al(mode);
            *(volatile unsigned char *)&stream->flags.bytes[1] = mode;
            unbuffered = text_mode_al(unbuffered | BUFFER_UNBUFFERED);
            line_buffered = text_changed_edi(1);
            *(volatile unsigned char *)&stream->flags.bytes[1] = unbuffered;
        }
#ifdef FWRITE_TEXT_LOOP_CONTEXT
        do {
            const unsigned char *source = text_cursor_edx(*(const unsigned char *volatile *)&next);
            unsigned character = post_chunk_eax((unsigned)*(const volatile unsigned char *)source);
            source = text_cursor_edx(source + 1);
            *(const unsigned char *volatile *)&next = source;
            fputc((int)character, stream);
            if (*(const volatile unsigned char *)&stream->flags.bytes[0] & STREAM_EOF_OR_ERROR)
                break;
            written = text_written_ecx(frame.written);
            written = text_written_ecx(written + 1);
            frame.written = written;
        } while (requested != written);
        if (line_buffered) {
            RuntimeStream *flush_target;
            unsigned char restored;

            mode = text_restore_dh(*(volatile unsigned char *)&stream->flags.bytes[1]);
            mode = text_restore_dh(mode & (unsigned char)~(BUFFER_LINE | BUFFER_UNBUFFERED));
            restored = text_restore_bl(mode);
            *(volatile unsigned char *)&stream->flags.bytes[1] = mode;
            restored = text_restore_bl(restored | BUFFER_LINE);
            flush_target = text_stream_eax(stream);
            *(volatile unsigned char *)&stream->flags.bytes[1] = restored;
            flush_stream(flush_target);
        }
#else
        do {
            unsigned char byte = *next++;
            fputc(byte, stream);
            if (stream->flags.bytes[0] & STREAM_EOF_OR_ERROR)
                break;
            ++frame.written;
        } while (frame.written != requested);
        if (line_buffered) {
            mode = *(volatile unsigned char *)&stream->flags.bytes[1] & (unsigned char)~(BUFFER_LINE | BUFFER_UNBUFFERED);
            *(volatile unsigned char *)&stream->flags.bytes[1] = mode;
            *(volatile unsigned char *)&stream->flags.bytes[1] = mode | BUFFER_LINE;
            flush_stream(stream);
        }
#endif
#else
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
#endif
    }

#ifdef FWRITE_RETURN_CONTEXT
    if (stream->flags.bytes[0] & STREAM_ERROR)
        frame.written = return_zero_ecx(0);
    {
        unsigned saved = return_saved_eax(frame.saved_status);
        unsigned divisor = return_divisor_edi(size);
        unsigned status = return_status_esi(stream->flags.word);
        status = return_status_esi(status | saved);
        stream->flags.word = status;
        return frame.written / divisor;
    }
#else
    if (stream->flags.bytes[0] & STREAM_ERROR)
        frame.written = 0;
    stream->flags.word |= frame.saved_status;
    return frame.written / size;
#endif
}
