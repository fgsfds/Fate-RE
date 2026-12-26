/* Load the DAC from interleaved red, green and blue bytes. */
#include "vgapal.h"
#ifdef FATE_DOS_SHORT_NAMES
#include "waitret.c"
#else
#include "wait_vertical_retrace.c"
#endif

extern unsigned count_register(void);
#pragma aux count_register = "" value [ecx] modify exact [];
extern unsigned zero_palette_index(unsigned);
#pragma aux zero_palette_index = "" parm [eax] value [eax] modify exact [edx];
extern unsigned outp(unsigned, unsigned);
#pragma intrinsic(outp)

/* LOOP uses all of ECX. The preceding retrace wait cleared the high word. */
extern void write_rgb(unsigned char *, unsigned, unsigned);
#pragma aux write_rgb = \
    "rgb: lodsb" "out dx,al" \
    "lodsb" "out dx,al" \
    "lodsb" "out dx,al" \
    "loop rgb" "cld" parm [esi] [edx] [ecx] modify exact [eax ecx edx esi];

void write_vga_palette(unsigned char *source)
{
    union { unsigned full; unsigned short word[2]; } count;
    unsigned port;
    unsigned index = zero_palette_index(0);
    outp(0x3c8, index);
    port = keep_port(0x3c9);
    count.full = count_register();
    count.word[0] = 256;
    write_rgb(source, port, count.full);
}
