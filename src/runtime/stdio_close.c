#include "rtstream.h"

extern StreamLink *open_streams;

extern int shutdown_open_stream(int, RuntimeStream *);
#pragma aux shutdown_open_stream "__shutdown_stream_" parm [edx] [eax] modify exact [eax edx];
extern RuntimeStream *match_stream_in_edx(RuntimeStream *);
#pragma aux match_stream_in_edx = parm [edx] value [edx] modify exact [];
extern RuntimeStream *read_candidate_in_ebx(RuntimeStream *);
#pragma aux read_candidate_in_ebx = parm [ebx] value [ebx] modify exact [];
int fclose(RuntimeStream *);
#pragma aux fclose modify exact [eax];
int fclose(RuntimeStream *stream)
{
    StreamLink *link, *next;
    RuntimeStream *candidate;
    RuntimeStream *match = match_stream_in_edx(stream);
    link = open_streams;
    for (;;) {
        if (!link)
            return -1;
        candidate = read_candidate_in_ebx(link->stream);
        if (match == candidate)
            break;
        link = link->next;
    }
    return shutdown_open_stream(1, candidate);
}

extern int __doclose(RuntimeStream *, int);
#pragma aux __doclose modify exact [eax edx];
extern void recycle_stream(RuntimeStream *);
#pragma aux recycle_stream modify exact [eax];
extern int close_result_in_edx(int);
#pragma aux close_result_in_edx = parm [edx] value [edx] modify exact [];
int __shutdown_stream(RuntimeStream *, int);
#pragma aux __shutdown_stream modify exact [eax edx];
int __shutdown_stream(RuntimeStream *stream, int mode)
{
    int status = close_result_in_edx(__doclose(stream, mode));
    recycle_stream(stream);
    return status;
}
