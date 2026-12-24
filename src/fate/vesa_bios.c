// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Real-mode VBE transfers and the protected-mode framebuffer selector.
 * Keep the allocator, its exit callback, query and mapping in CODE order. */
#include "vesa.h"

#define VIDEO_LIMIT ((4UL << 20) - 1)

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

extern void __far *_fmemcpy(void __far *, const void __far *, unsigned);
#pragma aux _fmemcpy modify exact [eax edx ebx ecx];

void free_video_dos_memory(void)
{
    DpmiRegisters regs;

    regs.eax.words.low = 0x101;
    regs.edx.words.low = (unsigned short)video_dos_allocation;
    int386(0x31, &regs, &regs);
    restore_dos_segments();
}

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

int query_vesa_mode(short mode, unsigned short *info)
{
    BiosRegisters registers;
    int result;

    registers.cx = mode;
    registers.ax = 0x4f01;
    get_vesa_mode_info(&registers, info, 256);
    result = registers.ax;
    if (result != 0x4f) {
        result = 0;
    } else {
        short flags = *info;
        result = (short)(flags & 1);
        if (result)
            result = 1;
    }
    return result;
}

extern int printf(const char *, ...);
#pragma aux printf parm caller [] modify exact [eax];

extern char map_video_allocate_error[];
extern char map_video_linear_error[];
extern char map_video_base_error[];
extern char map_video_limit_error[];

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
