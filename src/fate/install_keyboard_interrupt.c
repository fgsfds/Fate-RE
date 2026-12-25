#include "kbdvect.h"

extern volatile unsigned char key_fifo_read, key_fifo_write, key_state[256];
extern void __interrupt __far keyboard_interrupt(void);
extern KeyboardHandler dos_getvect(int vector);
#pragma aux dos_getvect "_dos_getvect_" parm [eax] value [dx eax] modify exact [eax edx];
extern void disable_interrupts(void), enable_interrupts(void);
#pragma aux disable_interrupts modify exact [eax];
#pragma aux enable_interrupts modify exact [eax];

void install_keyboard_interrupt(void)
{
    int index;

    key_fifo_read = 0;
    key_fifo_write = 0;
    /* A separate initializer keeps Watcom from calling __STOSB. */
    index = 0;
    for (; index < 256; ++index) {
        key_state[index] = 0;
    }

    previous_keyboard_vector = dos_getvect(9);
    disable_interrupts();
    dos_setvect(9, keyboard_interrupt);
    enable_interrupts();
}
