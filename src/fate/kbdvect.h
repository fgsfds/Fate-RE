#ifndef FATE_KBDVECT_H
#define FATE_KBDVECT_H

typedef void (__interrupt __far *KeyboardHandler)(void);
extern KeyboardHandler previous_keyboard_vector;

extern void dos_setvect(int vector, KeyboardHandler handler);
#pragma aux dos_setvect "_dos_setvect_" parm [eax] [ebx ecx] modify exact [eax ebx ecx];

#endif
