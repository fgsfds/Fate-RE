/* Synchronize on bit 3 of the VGA input status register. */
#include "vgapal.h"

extern unsigned keep_port(unsigned);
#pragma aux keep_port = "" parm [edx] value [edx] modify exact [];

/* Read only AL, leaving the other status bytes clear. */
extern void wait_retraces(long count, unsigned port, unsigned status);
#pragma aux wait_retraces = \
    "low: in al,dx" "test al,8" "jnz low" \
    "high: in al,dx" "test al,8" "jz high" \
    "loop low" "cld" parm [ecx] [edx] [eax] modify exact [eax ecx];

void wait_vertical_retrace(long count)
{
    unsigned port = keep_port(0);
    wait_retraces(count, port ^ 0x3da, 0);
}
