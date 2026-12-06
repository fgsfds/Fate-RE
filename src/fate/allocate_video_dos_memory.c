#include "dpmiregs.h"

extern int int386(int, DpmiRegisters *, DpmiRegisters *);
#pragma aux int386 modify exact [eax ebx edx];

extern unsigned video_dos_buffer_size, video_dos_allocation;
extern unsigned video_dos_segment;
extern const char video_dos_allocation_error[];
extern int print_runtime_message(const char *, ...);
#pragma aux print_runtime_message parm caller [] modify exact [eax];
extern void exit(int);
#pragma aux exit modify exact [eax];

typedef void ExitProcedure(void);
extern int register_exit_callback(ExitProcedure *);
#pragma aux register_exit_callback parm [eax] modify exact [eax ebx ecx edx];
extern void free_video_dos_memory(void);

#pragma pack(push, 1)
typedef union {
    DpmiSegments words;
    struct {
        unsigned short es, cs, ss, ds;
        unsigned long fs_gs;
    } copy;
} VideoSegments;
#pragma pack(pop)

extern void copy_video_to_dos(unsigned, unsigned short, unsigned, unsigned,
                              unsigned);
#pragma aux copy_video_to_dos "_fmemcpy_" parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];
extern void copy_video_from_dos(unsigned, unsigned, unsigned, unsigned short,
                                unsigned);
#pragma aux copy_video_from_dos "_fmemcpy_" parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];
extern void save_video_data_segment(void);
#pragma aux save_video_data_segment = "mov word ptr [esp + 0x28], ds" modify exact [];

extern int dpmi_real_mode_far_call(int, BiosRegisters *, BiosRegisters *,
                                   DpmiSegments *);
#pragma aux dpmi_real_mode_far_call parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

void get_vesa_mode_info(BiosRegisters *registers, void *buffer, unsigned size);
#pragma aux get_vesa_mode_info parm routine [eax] [edx] [ebx] modify exact [eax ebx edx];

void get_vesa_mode_info(BiosRegisters *registers, void *buffer, unsigned size)
{
    DpmiRegisters request;
    volatile VideoSegments segments;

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

    segments.words.es = (unsigned short)video_dos_segment;
    registers->di = 0;
    copy_video_to_dos(0, (unsigned short)video_dos_allocation,
                      (unsigned)buffer,
                      (save_video_data_segment(), segments.copy.fs_gs), size);
    dpmi_real_mode_far_call(0x10, registers, registers,
                            (DpmiSegments *)&segments.words);
    copy_video_from_dos((unsigned)buffer, segments.copy.fs_gs, 0,
                        (unsigned short)video_dos_allocation, size);
}
