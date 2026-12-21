#ifndef FATE_VGAPAL_H
#define FATE_VGAPAL_H

/* Wait a positive number of retraces before a DAC upload. The wait clears
   ECX and DF. The upload sets only CX and advances ESI by 256 RGB triples. */
extern void wait_vertical_retrace(long);
#pragma aux wait_vertical_retrace parm [ecx] modify exact [eax ecx edx];
extern void write_vga_palette(unsigned char *);
#pragma aux write_vga_palette parm [esi] modify exact [eax ecx edx esi];

#endif
