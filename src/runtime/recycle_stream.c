#include "rtstream.h"

extern StreamLink *open_streams;

extern StreamLink *recycled_streams;
extern void free(void *);
#pragma aux free modify exact [eax];
extern StreamLink *hold_link_in_edx(StreamLink *);
#pragma aux hold_link_in_edx = parm [edx] value [edx] modify exact [];
extern StreamLink *hold_link_in_eax(StreamLink *);
#pragma aux hold_link_in_eax = parm [eax] value [eax] modify exact [];
extern StreamLink *hold_next_in_ebx(StreamLink *);
#pragma aux hold_next_in_ebx = parm [ebx] value [ebx] modify exact [];

extern RuntimeStream *hold_stream_in_ebx(RuntimeStream *);
#pragma aux hold_stream_in_ebx = parm [ebx] value [ebx] modify exact [];
extern StreamLink **hold_link_slot(StreamLink **);
#pragma aux hold_link_slot = parm [edx] value [edx] modify exact [];
extern RuntimeStream *hold_matching_stream(RuntimeStream *);
#pragma aux hold_matching_stream = parm [ecx] value [ecx] modify exact [];
void recycle_stream(RuntimeStream *);
#pragma aux recycle_stream modify exact [eax];
void recycle_stream(RuntimeStream *stream)
{
    RuntimeStream *wanted = hold_stream_in_ebx(stream);
    StreamLink **slot = hold_link_slot(&open_streams);
    StreamLink *link, *next;
    RuntimeStream *candidate;
scan:
    link = hold_link_in_eax(*slot);
    if (!link)
        goto done;
    candidate = hold_matching_stream(link->stream);
    if (wanted == candidate)
        goto matched;
    slot = hold_link_slot(&link->next);
    goto scan;

matched:
    candidate = hold_matching_stream(candidate);
    wanted->flags.bytes[0] = candidate->flags.bytes[0] | 3;
    *slot = hold_next_in_ebx(link->next);
    next = hold_link_in_edx(recycled_streams);
    recycled_streams = link;
    link->next = next;
done:
    return;
}

void free_recycled_streams(void);
#pragma aux free_recycled_streams modify exact [eax];
void free_recycled_streams(void)
{
    StreamLink *link, *next, *allocation;
    while (link = hold_link_in_edx(recycled_streams)) {
        allocation = hold_link_in_eax(link);
        next = hold_link_in_edx(link->next);
        free(allocation);
        recycled_streams = next;
    }
}
