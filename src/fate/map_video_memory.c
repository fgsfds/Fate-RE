#include "dpmiregs.h"

extern int int386(int, DpmiRegisters *, DpmiRegisters *);
#pragma aux int386 modify exact [eax ebx edx];

typedef union {
    unsigned long value;
    struct { unsigned short low, upper; } words;
} VideoBase;
extern volatile VideoBase mapped_video_base;

/* The 28-byte DPMI packet is at ESP; CX keeps the allocated selector live. */
extern void set_video_descriptor_base(void);
#pragma aux set_video_descriptor_base = \
    "mov edi, 7" "xor edx, edx" "xor ebx, ebx" \
    "mov dx, [esp + 4]" "mov bx, [esp + 8]" "shl edx, 16" \
    "mov [esp], di" "add edx, ebx" "mov ebx, esp" \
    "mov dword ptr mapped_video_base, edx" "sar edx, 16" \
    "mov ax, word ptr mapped_video_base" "mov [esp + 8], dx" \
    "mov [esp + 0ch], ax" "mov edx, esp" "mov eax, 0x31" \
    "mov [esp + 4], cx" "call int386" \
    modify exact [eax ebx edx edi];
extern void set_video_descriptor_limit(void);
#pragma aux set_video_descriptor_limit = \
    "mov eax, 8" "mov edx, 0x3f" "mov ebx, 0xffff" \
    "mov [esp], ax" "mov [esp + 8], dx" "mov [esp + 0ch], bx" \
    "mov ebx, esp" "mov edx, esp" "mov eax, 0x31" \
    "mov [esp + 4], cx" "call int386" \
    modify exact [eax ebx edx];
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
    DpmiRegisters regs;
    DpmiRegister selector;

    regs.eax.words.low = 0;
    regs.ecx.words.low = 1;
    int386(0x31, &regs, &regs);
    restore_dos_segments();
    if (regs.carry.value != 0) {
        printf(map_video_allocate_error);
        exit(0);
    }

    selector.value = 0;
    selector.words.low = regs.eax.words.low;
    regs.eax.words.low = 9;
    regs.ebx.words.low = selector.words.low;
    regs.ecx.words.low = 0x8092;
    int386(0x31, &regs, &regs);
    restore_dos_segments();

    regs.eax.words.low = 0x800;
    regs.ebx.words.low = (unsigned short)(physical_base >> 16);
    regs.ecx.words.low = (unsigned short)physical_base;
    regs.esi.words.low = 0x3f;
    regs.edi.words.low = 0xffff;
    int386(0x31, &regs, &regs);
    restore_dos_segments();
    if (regs.carry.value != 0) {
        printf(map_video_linear_error);
        exit(0);
    }

    set_video_descriptor_base();
    restore_dos_segments();
    if (regs.carry.value != 0) {
        printf(map_video_base_error);
        exit(0);
    }

    set_video_descriptor_limit();
    restore_dos_segments();
    if (regs.carry.value != 0) {
        printf(map_video_limit_error);
        exit(0);
    }
    return (void __far *)((__segment)selector.words.low :> (void *)0);
}
