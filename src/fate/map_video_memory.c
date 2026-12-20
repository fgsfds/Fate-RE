// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

#include "dpmiregs.h"

#define VIDEO_LIMIT ((4UL << 20) - 1)

extern int int386(int, DpmiRegisters *, DpmiRegisters *);
#pragma aux int386 modify exact [eax ebx edx];

extern char *mapped_video_base;

extern int printf(const char *, ...);
#pragma aux printf parm caller [] modify exact [eax];
extern void exit(int);
#pragma aux exit modify exact [eax];

extern char map_video_allocate_error[];
extern char map_video_linear_error[];
extern char map_video_base_error[];
extern char map_video_limit_error[];
void __far *map_video_memory(long physical_base);
#pragma aux map_video_memory parm routine [eax] value [dx eax] modify exact [eax edx];
void __far *map_video_memory(long physical_base)
{
    long selector;
    DpmiRegisters regs;

    regs.eax.words.low = 0;
    regs.ecx.words.low = 1;
    int386(0x31, &regs, &regs);
    restore_dos_segments();
    if (regs.carry.value != 0) {
        printf(map_video_allocate_error);
        exit(0);
    }

    /* Set access rights. The original does not test carry after this call. */
    selector = regs.eax.words.low;
    regs.eax.words.low = 9;
    regs.ebx.words.low = selector;
    regs.ecx.words.low = 0x8092;
    int386(0x31, &regs, &regs);
    restore_dos_segments();

    /* Map the physical framebuffer, then set the selector base and limit. */
    regs.eax.words.low = 0x800;
    regs.ebx.words.low = physical_base >> 16;
    regs.ecx.words.low = physical_base & 0xffff;
    regs.esi.words.low = VIDEO_LIMIT >> 16;
    regs.edi.words.low = VIDEO_LIMIT & 0xffff;
    int386(0x31, &regs, &regs);
    restore_dos_segments();
    if (regs.carry.value != 0) {
        printf(map_video_linear_error);
        exit(0);
    }

    mapped_video_base = (char *)(((unsigned long)regs.ebx.words.low << 16) + regs.ecx.words.low);

    regs.eax.words.low = 7;
    regs.ebx.words.low = selector;
    regs.ecx.words.low = (long)mapped_video_base >> 16;
    regs.edx.words.low = (long)mapped_video_base & 0xffff;
    int386(0x31, &regs, &regs);
    restore_dos_segments();
    if (regs.carry.value != 0) {
        printf(map_video_base_error);
        exit(0);
    }

    regs.eax.words.low = 8;
    regs.ebx.words.low = selector;
    regs.ecx.words.low = VIDEO_LIMIT >> 16;
    regs.edx.words.low = VIDEO_LIMIT & 0xffff;
    int386(0x31, &regs, &regs);
    restore_dos_segments();
    if (regs.carry.value != 0) {
        printf(map_video_limit_error);
        exit(0);
    }
    return (void __far *)((__segment)selector :> (void *)0);
}
