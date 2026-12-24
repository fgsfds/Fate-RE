#include "dpmiregs.h"

extern int int386(int, DpmiRegisters *, DpmiRegisters *);
#pragma aux int386 modify exact [eax ebx edx];

extern unsigned short dos_segment, dos_buffer_offset;

void __far *allocate_dos_memory(short size)
{
    DpmiRegisters regs;
    regs.eax.value = 0x100;
    regs.ebx.value = (size + 16) / 16;
    int386(0x31, &regs, &regs);
    if (!regs.carry.value) {
        dos_segment = regs.eax.words.low;
        dos_buffer_offset = 0;
        return (void __far *)(void *)((unsigned long)regs.eax.words.low << 4);
    }
    return 0;
}
