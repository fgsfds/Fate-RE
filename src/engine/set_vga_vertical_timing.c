/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
#include "vgaport.h"

#ifndef FATE_ENGINE_UNIT
/* Some index writes still need the original full-register calling sequence. */
extern void koutp(long port, long data);
extern long kinp(long port);
#pragma aux koutp = "out dx,al" parm [edx] [eax] modify exact []
#pragma aux kinp = "in al,dx" parm nomemory [edx] value [eax] modify exact [eax]
#endif

#define CRTC 0x3d4
#define DATA (CRTC + 1)

/* Provisional register constraint for the first data write. Without
 * it Watcom swaps the saved total and blank start in ESI and EDI.
 * This binding emits no instructions. */
extern long total_for_crtc(long);
#pragma aux total_for_crtc = "" parm [eax] value [eax] modify exact []

#ifndef FATE_ENGINE_UNIT
/* This translation unit shares the restore-and-return sequence. */
extern void finish_vertical_timing(void);
#pragma aux finish_vertical_timing aborts modify exact [];
#endif

void set_vga_vertical_timing(long total, long blank_start, long blank_end,
                             long retrace_start, long retrace_end, long display_end)
{
    unsigned char overflow;
    koutp(CRTC, 0x11);
    outp(DATA, kinp(DATA) & 0x7f);
    koutp(CRTC, 6);
    outp(DATA, total_for_crtc(total) & 255);

    /* Pack bits 8 and 9 into CRTC overflow, preserving bit 4. */
    overflow = (total & 0x100) >> 8;
    overflow += (display_end & 0x100) >> 7;
    overflow += (retrace_start & 0x100) >> 6;
    overflow += (blank_start & 0x100) >> 5;
    overflow = overflow + ((total & 0x200) >> 4);
    overflow += (display_end & 0x200) >> 3;
    overflow += (retrace_start & 0x200) >> 2;
    koutp(CRTC, 7);
    outp(DATA, (kinp(DATA) & 0x10) | overflow);

    /* The high bit of vertical blank start lives in the scanline register. */
    outp(CRTC, vga_index(9));
    outp(DATA, (kinp(DATA) & 0xdf) | ((blank_start & 0x200) >> 4));
    outp(CRTC, vga_index(0x10));
    outp(DATA, retrace_start & 255);
    koutp(CRTC, 0x11);
    outp(DATA, (retrace_end & 15) + (kinp(DATA) & 0xf0));
    koutp(CRTC, 0x12);
    outp(DATA, display_end & 255);
    koutp(CRTC, 0x15);
    outp(DATA, blank_start & 255);
    koutp(CRTC, 0x16);
    outp(DATA, blank_end & 255);
    koutp(CRTC, 9);
    outp(DATA, kinp(DATA) & 0xfe);
#ifndef FATE_ENGINE_UNIT
    finish_vertical_timing();
#endif
}
