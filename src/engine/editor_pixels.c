/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman.
 * See BUILDLIC.TXT. C counterparts for parts of the editor's inline
 * primitives. Only the selected instructions execute in draw2dscreen.
 * Empty bindings describe the live registers across the original
 * conditional branch, word shift and byte rotate. */
typedef unsigned long Dword;
extern unsigned outpw(unsigned, unsigned);
#pragma intrinsic(outpw);

unsigned long map_wall_magnitude(long delta)
{
    return delta < 0 ? 0UL - (unsigned long)delta : (unsigned long)delta;
}

extern void controller(Dword);
#pragma aux controller = "" parm [edx] modify exact [];
extern Dword port_word(void);
#pragma aux port_word = "" value [edx] modify exact [];
#define select_controller() controller((port_word() & 0xffff0000UL) | 0x3ce)
extern void mask_index(Dword);
#pragma aux mask_index = "" parm [ecx] modify exact [];
extern void mask_word(Dword);
#pragma aux mask_word = "" parm [eax] modify exact [];

#pragma aux map_set_color parm [edx] [eax] modify exact [];
void map_set_color(unsigned port, unsigned color)
{
    outpw(port, color);
}

#pragma aux map_start_pixel parm [edi] modify exact [eax ecx edx];
void map_start_pixel(Dword offset)
{
    mask_index(offset);
    mask_word(0x8008);
    select_controller();
}

/* The read primes the VGA latches. CL receives its value. The write
 * uses AL from the mask word, preserved across the port output. */
extern unsigned char mask_byte(void);
#pragma aux mask_byte = "" value [al] modify exact [];
extern void read_latches(unsigned char);
#pragma aux read_latches = "" parm [cl] modify exact [];
extern void pixel_index(Dword);
#pragma aux pixel_index = "" parm [edi] modify exact [];
extern Dword current_index(void);
#pragma aux current_index = "" value [edi] modify exact [];
#pragma aux map_latch_pixel parm [edi] [edx] [eax] modify exact [edi ecx];
void map_latch_pixel(Dword offset, unsigned port, unsigned mask)
{
    pixel_index(offset >> 3);
    outpw(port, mask);
    read_latches(*(volatile unsigned char *)(0xa0000 + current_index()));
    *(volatile unsigned char *)(0xa0000 + current_index()) = mask_byte();
}
