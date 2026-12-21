#ifndef BUILD_VGA_PORT_H
#define BUILD_VGA_PORT_H

/* Watcom emits OUT directly. Only the low byte or word reaches the port. */
extern unsigned outp(unsigned port, unsigned value);
extern unsigned outpw(unsigned port, unsigned value);
#pragma intrinsic(outp)
#pragma intrinsic(outpw)

/* Bind the index to EAX before OUT AL. A bare constant loads only AL
 * and leaves the high bytes of the accumulator intact. */
extern unsigned vga_index(unsigned index);
#pragma aux vga_index = "" parm [eax] value [eax] modify exact [];

#endif
