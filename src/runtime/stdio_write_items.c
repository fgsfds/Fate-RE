/* Shared Fate-RE and Deer-RE fwrite reconstruction. The saved-status
 * and mode registers follow Deer-RE 7585db30, src/runtime/fwrite.c.
 * Here write() must accept the entire chunk, even on the direct path. */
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

/* These empty Watcom register constraints emit no instructions. The
 * request survives buffer allocation in EBX. Only the text path needs
 * that total after the binary path has saved its own remaining count. */
extern unsigned request_in_ebx(unsigned value);
#pragma aux request_in_ebx = parm [ebx] value [ebx] modify exact [];
extern unsigned current_request(void);
#pragma aux current_request = value [ebx] modify exact [];

extern unsigned in_eax(unsigned);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern unsigned char *target_in_esi(unsigned char *value);
#pragma aux target_in_esi = parm [esi] value [esi] modify exact [];
extern unsigned in_edi(unsigned);
#pragma aux in_edi = parm [edi] value [edi] modify exact [];
extern unsigned char mode_in_bh(unsigned char);
#pragma aux mode_in_bh = parm [bh] value [bh] modify exact [];
extern unsigned in_edx(unsigned);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];

extern const unsigned char *source_in_esi(const unsigned char *value);
#pragma aux source_in_esi = parm [esi] value [esi] modify exact [];
extern unsigned char mode_in_cl(unsigned char);
#pragma aux mode_in_cl = parm [cl] value [cl] modify exact [];
extern unsigned char mode_in_ch(unsigned char);
#pragma aux mode_in_ch = parm [ch] value [ch] modify exact [];
extern unsigned char mode_in_al(unsigned char);
#pragma aux mode_in_al = parm [al] value [al] modify exact [];
extern const unsigned char *source_in_edx(const unsigned char *);
#pragma aux source_in_edx = parm [edx] value [edx] modify exact [];
extern unsigned in_ecx(unsigned);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
extern unsigned char mode_in_dh(unsigned char);
#pragma aux mode_in_dh = parm [dh] value [dh] modify exact [];
extern unsigned char mode_in_bl(unsigned char);
#pragma aux mode_in_bl = parm [bl] value [bl] modify exact [];
extern RuntimeStream *stream_in_eax(RuntimeStream *);
#pragma aux stream_in_eax = parm [eax] value [eax] modify exact [];
extern unsigned char flags_in_dl(unsigned char);
#pragma aux flags_in_dl = parm [dl] value [dl] modify exact [];
extern unsigned in_esi(unsigned);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];

unsigned write_items(const unsigned char *, unsigned, unsigned, RuntimeStream *);
#pragma aux write_items "fwrite_" modify exact [eax ebx ecx edx];
unsigned write_items(const unsigned char *next, unsigned size, unsigned count, RuntimeStream *stream)
{
    unsigned requested;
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
        allocate_stream_buffer(stream_in_eax(stream));

    {
        unsigned saved = in_eax(stream->flags.word);
        unsigned char mode = flags_in_dl(stream->flags.bytes[0]);
        unsigned zero = in_esi(0);

        saved = in_eax(saved & STREAM_EOF_OR_ERROR);
        mode = flags_in_dl(mode & (unsigned char)~STREAM_EOF_OR_ERROR);
        frame.written = zero;
        frame.saved_status = saved;
        stream->flags.bytes[0] = mode;
    }

    if (stream->flags.bytes[0] & STREAM_BINARY) {
        frame.remaining = current_request();

        do {
            unsigned left;
            if (stream->buffered == 0 && (left = in_eax(frame.remaining)) >= stream->capacity) {
                long result;
                /* Round down to 512 bytes by clearing bit 8 and then AL.
                 * A smaller final block goes to write() in full. */
                unsigned chunk = in_eax(left & ~(DIRECT_WRITE_BLOCK / 2U)) & ~0xffU;
                frame.chunk = chunk;
                if (!chunk)
                    frame.chunk = frame.remaining;
                {
                    const unsigned char *source = source_in_edx(next);
                    result = write(stream->descriptor, source, frame.chunk);
                }
                if (result == -1) {
                    stream->flags.bytes[0] |= STREAM_ERROR;
                } else if ((unsigned)result != frame.chunk) {
                    set_errno(12);
                    stream->flags.bytes[0] |= STREAM_ERROR;
                }
            } else {
                unsigned free_space = in_eax(stream->capacity - (unsigned)stream->buffered);
                unsigned remaining = in_ecx(frame.remaining);
                frame.chunk = free_space;
                if (free_space > remaining)
                    frame.chunk = remaining;
                {
                    const unsigned char *source = source_in_esi(next);
                    memcpy(stream->next, source, frame.chunk);
                }
                {
                    unsigned delta, buffered, capacity, updated;
                    unsigned char *target;
                    unsigned char mode;
                    delta = in_eax(frame.chunk);
                    target = target_in_esi(*(unsigned char *volatile *)&stream->next);
                    buffered = in_edi((unsigned)stream->buffered);
                    target = target_in_esi(target + delta);
                    mode = stream->flags.bytes[1];
                    *(unsigned char *volatile *)&stream->next = target;
                    buffered = in_edi(buffered + delta);
                    capacity = in_edx(stream->capacity);
                    *(volatile long *)&stream->buffered = (long)buffered;
                    mode = mode_in_bh(mode | BUFFER_DIRTY);
                    updated = in_eax((unsigned)*(volatile long *)&stream->buffered);
                    stream->flags.bytes[1] = mode;
                    if (updated == capacity || (mode & BUFFER_LINE))
                        flush_stream(stream);
                }
            }
            {
                /* This is also the error path. The request advances by
                 * the whole chunk. A fresh error discards the count below. */
                unsigned delta, written, remaining;
                const unsigned char *source;

                delta = in_eax(frame.chunk);
                source = source_in_esi(next);
                written = in_edi(frame.written);
                remaining = frame.remaining;
                source += delta;
                written += delta;
                next = source;
                frame.written = written;
                remaining -= delta;
                frame.remaining = remaining;
                if (!remaining)
                    break;
            }
        } while (!(stream->flags.bytes[0] & STREAM_ERROR));
    } else {
        unsigned char mode, unbuffered;
        unsigned line_buffered;
        unsigned written;

        mode = mode_in_cl(*(volatile unsigned char *)&stream->flags.bytes[1]);
        line_buffered = 0;
        /* Temporarily use unbuffered fputc. The mode is cleared before
         * each replacement, including restoration after an error. */
        if (mode & BUFFER_LINE) {
            mode = mode_in_ch(mode & (unsigned char)~(BUFFER_LINE | BUFFER_UNBUFFERED));
            unbuffered = mode_in_al(mode);
            *(volatile unsigned char *)&stream->flags.bytes[1] = mode;
            unbuffered = mode_in_al(unbuffered | BUFFER_UNBUFFERED);
            line_buffered = in_edi(1);
            *(volatile unsigned char *)&stream->flags.bytes[1] = unbuffered;
        }
        do {
            const unsigned char *source = source_in_edx(next);
            unsigned character = (unsigned)*source;
            ++source;
            next = source;
            fputc((int)character, stream);
            if (stream->flags.bytes[0] & STREAM_EOF_OR_ERROR)
                break;
            written = in_ecx(frame.written);
            written = in_ecx(written + 1);
            frame.written = written;
        } while (requested != written);
        if (line_buffered) {
            RuntimeStream *flush_target;
            unsigned char restored;

            mode = *(volatile unsigned char *)&stream->flags.bytes[1];
            mode = mode_in_dh(mode & (unsigned char)~(BUFFER_LINE | BUFFER_UNBUFFERED));
            restored = mode_in_bl(mode);
            *(volatile unsigned char *)&stream->flags.bytes[1] = mode;
            restored = mode_in_bl(restored | BUFFER_LINE);
            flush_target = stream_in_eax(stream);
            *(volatile unsigned char *)&stream->flags.bytes[1] = restored;
            flush_stream(flush_target);
        }
    }

    if (stream->flags.bytes[0] & STREAM_ERROR)
        frame.written = 0;
    {
        unsigned saved = in_eax(frame.saved_status);
        unsigned divisor = in_edi(size);
        unsigned status = stream->flags.word;
        unsigned written;

        status = in_esi(status | saved);
        written = in_eax(frame.written);
        stream->flags.word = status;
        return written / divisor;
    }
}
