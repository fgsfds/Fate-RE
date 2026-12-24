#ifndef FATE_VESA_H
#define FATE_VESA_H

#include "dpmiregs.h"

#pragma pack(1)
typedef struct {
    unsigned char signature[4], version_and_oem[6];
    unsigned char capabilities[4];
    unsigned long mode_list;
    unsigned char other[494];
} VesaController;
#pragma pack()

typedef struct { unsigned short x, y; } PageOffset;
/* WCC386 passes these VBE inputs in EAX, EDX, EBX and ECX. */
typedef void (*VesaEntry)(long, long, long, long);

extern VesaController vesa_controller_info;
extern VesaEntry vesa_pm_set_window, vesa_pm_set_display_start;
extern long bank_shift, skip_bank_switch, linear_framebuffer_enabled;
extern long use_software_framebuffer, display_page_bytes;
extern char *software_framebuffer, *draw_page_address, *mapped_video_base;
extern unsigned long linear_page_addresses[];
extern PageOffset page_offsets[];

extern int dpmi_real_mode_interrupt(int, const BiosRegisters *, BiosRegisters *);
#pragma aux dpmi_real_mode_interrupt parm routine [eax] [edx] [ebx] modify exact [eax ebx edx];
extern int dpmi_real_mode_far_call(int, const BiosRegisters *, BiosRegisters *, BiosSegments *);
#pragma aux dpmi_real_mode_far_call parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

extern void get_vesa_mode_info(BiosRegisters *, void *, unsigned);
#pragma aux get_vesa_mode_info parm routine [eax] [edx] [ebx] modify exact [eax ebx edx];
extern int query_vesa_mode(short, unsigned short *);
extern void __far *map_video_memory(long);
#pragma aux map_video_memory parm routine [eax] value [dx eax] modify exact [eax edx];

#endif
