/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
#ifndef SLOPE_SQRT_H
#define SLOPE_SQRT_H

extern unsigned short sqrtable[];

extern unsigned long square_value(void);
#pragma aux square_value = value [eax] modify exact [];
extern unsigned long sqrt_entry(unsigned long);
#pragma aux sqrt_entry = "movzx eax,word ptr sqrtable[eax*2]" parm [eax] value [eax] modify exact [eax];
extern unsigned char shift_count(unsigned char);
#pragma aux shift_count = parm [cl] value [cl] modify exact [];
extern unsigned char width_register(void);
#pragma aux width_register = value [cl] modify exact [];
extern unsigned long shrink_square(unsigned long, unsigned char);
#pragma aux shrink_square = "sar eax,cl" parm [eax] [cl] value [eax] modify exact [eax];
extern unsigned long expand_root(unsigned long, unsigned char);
#pragma aux expand_root = "sar cl,1" "shl eax,cl" parm [eax] [cl] value [eax] modify exact [eax ecx];

/* The caller supplies the BSR result in CL and the magnitude in EAX.
 * Reduce the index by an even shift, then undo half the shift on the root. */
#define LOOKUP_ROOT(width, root) do { \
    unsigned char shift; \
    if ((width) < 11) \
        (root) = sqrt_entry(square_value()); \
    else { \
        shift_count(width_register() - 9); \
        shift = shift_count(width_register() & 0xfe); \
        (root) = expand_root(sqrt_entry(shrink_square(square_value(), shift)), shift); \
    } \
} while (0)

#endif
