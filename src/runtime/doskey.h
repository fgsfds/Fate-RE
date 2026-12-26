#ifndef RUNTIME_DOSKEY_H
#define RUNTIME_DOSKEY_H

extern int pending_console_char;
extern int clear_value_in_edx(int);
#pragma aux clear_value_in_edx = parm [edx] value [edx] modify exact [];
/* DOS input service 01h echoes the character, while 08h reads without echo. */
extern unsigned dos_read_console(unsigned char);
#pragma aux dos_read_console = "int 21h" parm [ah] value [eax] modify exact [eax];

#endif
