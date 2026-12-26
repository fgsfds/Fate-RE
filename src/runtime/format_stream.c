/* Adapted from Deer-RE 66896e14 for the DOS CLIB3R member. */
#include "rtstream.h"

typedef struct {
    RuntimeStream *stream;
    unsigned state[3];
    int count;
} Output;

extern int fputc(int, RuntimeStream *);
extern void __ioalloc(RuntimeStream *);
extern int __flush(RuntimeStream *);
extern int __prtf(RuntimeStream *, const char *, void *, void (*)(Output *, int));

static void file_putc(Output *out, int c)
{
    fputc(c, out->stream);
    ++out->count;
}

/* Keep the clear and set operations separate. The older runtime stores
   the intermediate mode before enabling or restoring buffering. */
int __fprtf(RuntimeStream *stream, const char *format, void *args)
{
    enum { ERROR_FLAG = 0x20, EOF_AND_ERROR = 0x30, BUFFERED = 1, UNBUFFERED = 4 };
    unsigned saved;
    int buffered;
    int result;

    /* Save EOF and error, then test only errors from this write. */
    saved = stream->flags.word & EOF_AND_ERROR;
    stream->flags.word &= ~EOF_AND_ERROR;
    if (!stream->buffer)
        __ioalloc(stream);
    /* Buffer an unbuffered stream for the duration of this format. */
    buffered = 0;
    if (stream->flags.bytes[1] & UNBUFFERED) {
        stream->flags.bytes[1] &= ~(BUFFERED | UNBUFFERED);
        stream->flags.bytes[1] |= BUFFERED;
        buffered = 1;
    }
    result = __prtf(stream, format, args, file_putc);
    if (buffered) {
        stream->flags.bytes[1] &= ~(BUFFERED | UNBUFFERED);
        stream->flags.bytes[1] |= UNBUFFERED;
        __flush(stream);
    }
    if (stream->flags.word & ERROR_FLAG)
        result = -1;
    stream->flags.word |= saved;
    return result;
}
