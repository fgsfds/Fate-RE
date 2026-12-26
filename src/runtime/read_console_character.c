#include "doskey.h"

int read_console_character(void);
#pragma aux read_console_character modify exact [eax];
int read_console_character(void)
{
    int zero = clear_value_in_edx(0);
    int key = pending_console_char;
    pending_console_char = zero;
    if (!key)
        return dos_read_console(1) & 0xff;
    return key;
}
