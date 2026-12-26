#include "doskey.h"

int getch(void);
#pragma aux getch modify exact [eax];
int getch(void)
{
    int zero = clear_value_in_edx(0);
    int key = pending_console_char;
    pending_console_char = zero;
    if (!key)
        return dos_read_console(8) & 0xff;
    return key;
}
