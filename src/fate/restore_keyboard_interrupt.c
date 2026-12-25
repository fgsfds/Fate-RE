#include "kbdvect.h"

void restore_keyboard_interrupt(void)
{
    dos_setvect(9, previous_keyboard_vector);
    /* The BIOS keyboard flags are at linear address 0x417. */
    *(volatile unsigned short *)0x417 &= 0xfcf0;
}
