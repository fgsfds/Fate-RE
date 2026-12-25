// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

extern unsigned video_dos_buffer_size, video_dos_allocation;
extern unsigned char vesa_probe_attempted;

void reset_vesa_state(void)
{
    video_dos_buffer_size = 1024;
    video_dos_allocation = 0;
    vesa_probe_attempted = 0;
}
