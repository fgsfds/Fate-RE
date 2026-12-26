#include "rtstream.h"

extern StreamLink *open_streams;
extern int flush_stream(RuntimeStream *);
#pragma aux flush_stream modify exact [eax];

int flush_matching_streams(unsigned long mask);

/* Place this wrapper first so Watcom falls through to the shared body. */
int flushall(void)
{
    return flush_matching_streams(~0UL);
}

int flush_matching_streams(unsigned long mask)
{
    StreamLink *link = open_streams;
    int count = 0;
    goto check_link;
    do {
        RuntimeStream *stream = link->stream;
        if (stream->flags.word & mask) {
            ++count;
            if (stream->flags.bytes[1] & 0x10)
                flush_stream(stream);
        }
        link = link->next;
check_link:
        ;
    } while (link);
    return count;
}
