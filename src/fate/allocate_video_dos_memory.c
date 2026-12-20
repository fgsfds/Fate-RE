// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

#include "dpmiregs.h"

extern int int386(int, DpmiRegisters *, DpmiRegisters *);
#pragma aux int386 modify exact [eax ebx edx];

extern unsigned video_dos_buffer_size, video_dos_allocation;
extern unsigned video_dos_segment;
#define DOS_BUFFER (void __far *)((__segment)video_dos_allocation :> (void *)0)
extern const char video_dos_allocation_error[];
extern int print_runtime_message(const char *, ...);
#pragma aux print_runtime_message parm caller [] modify exact [eax];
extern void exit(int);
#pragma aux exit modify exact [eax];

typedef void ExitProcedure(void);
extern int register_exit_callback(ExitProcedure *);
#pragma aux register_exit_callback parm [eax] modify exact [eax ebx ecx edx];
extern void free_video_dos_memory(void);

extern void __far *_fmemcpy(void __far *, const void __far *, unsigned);
#pragma aux _fmemcpy modify exact [eax edx ebx ecx];

extern int dpmi_real_mode_far_call(int, const BiosRegisters *, BiosRegisters *,
                                   BiosSegments *);
#pragma aux dpmi_real_mode_far_call parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

void get_vesa_mode_info(BiosRegisters *registers, void *buffer, unsigned size);
#pragma aux get_vesa_mode_info parm routine [eax] [edx] [ebx] modify exact [eax ebx edx];

void get_vesa_mode_info(BiosRegisters *registers, void *buffer, unsigned size)
{
    BiosSegments segments;
    DpmiRegisters request;

    if (video_dos_allocation == 0) {
        request.eax.words.low = 0x100;
        request.ebx.words.low = (unsigned short)(((long)video_dos_buffer_size + 15L) >> 4);
        int386(0x31, &request, &request);
        restore_dos_segments();
        if (request.carry.value != 0) {
            print_runtime_message(video_dos_allocation_error);
            exit(0);
        }
        video_dos_allocation = request.edx.words.low;
        video_dos_segment = request.eax.words.low;
        register_exit_callback(free_video_dos_memory);
    }

    segments.es = (unsigned short)video_dos_segment;
    registers->di = 0;
    /* The BIOS uses ES:DI. The far copies use the protected-mode selector. */
    _fmemcpy(DOS_BUFFER, buffer, size);
    dpmi_real_mode_far_call(0x10, registers, registers, &segments);
    _fmemcpy(buffer, DOS_BUFFER, size);
}
