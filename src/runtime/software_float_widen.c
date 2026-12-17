/* The runtime entry takes EAX and returns the two words in EDX:EAX. */
/* Zero and infinity jump to the shared return with their result in place. */
extern void route_zero(void);
#pragma aux route_zero = "jne short nonzero" "db 0ebh, 49h" /* marker-rel8 +5,+6 */ "nonzero:" modify exact [];
extern unsigned long eax_value(void);
#pragma aux eax_value = value [eax] modify exact [];
extern void in_eax(unsigned long);
#pragma aux in_eax = parm [eax] modify exact [];
extern void pack_infinity(void);
#pragma aux pack_infinity = "db 0ebh, 35h" /* marker-rel8 +4,+5 */ aborts modify exact [edx];

extern unsigned long magnitude(void);
#pragma aux magnitude = value [edx] modify exact [];
extern void in_edx(unsigned long);
#pragma aux in_edx = parm [edx] modify exact [];
extern void begin_subnormal(void);
#pragma aux begin_subnormal = "push ecx" modify exact [];
extern unsigned long exponent_adjustment(void);
#pragma aux exponent_adjustment = value [ecx] modify exact [];
extern void in_ecx(unsigned long);
#pragma aux in_ecx = parm [ecx] modify exact [];
extern void finish_subnormal(void);
#pragma aux finish_subnormal = "pop ecx" modify exact [];
/* Carry moves the sign bit from the low word into the high word. */
extern void shift_pair(void);
#pragma aux shift_pair = "rcr edx,1" modify exact [edx];
extern void rotate_low(void);
#pragma aux rotate_low = "ror eax,4" modify exact [eax];

void float_to_double(unsigned long);
#pragma aux float_to_double parm [eax] modify exact [eax ecx edx];
void float_to_double(unsigned long bits)
{
    in_edx(bits & 0x7fffffffUL);
    route_zero();
    if (magnitude() == 0x7f800000UL) {
        in_edx(eax_value() | 0x7ff00000UL);
        {
            unsigned long low = eax_value();
            in_eax(low - low);
        }
        pack_infinity();
    }
    if (!(magnitude() & 0x7f800000UL)) {
        in_eax(eax_value() ^ magnitude());
        begin_subnormal();
        {
            unsigned long counter = exponent_adjustment();
            in_ecx(counter - counter);
        }
        do {
            in_ecx(exponent_adjustment() + 0x00800000UL);
            in_edx(magnitude() + magnitude());
        } while (!(magnitude() & 0x00800000UL));
        in_eax(magnitude() | eax_value());
        in_edx(magnitude() - exponent_adjustment());
        finish_subnormal();
    }
    in_edx((unsigned long)((long)magnitude() >> 2));
    in_eax(eax_value() + eax_value());
    shift_pair();
    in_eax(eax_value() & 0x0eUL);
    rotate_low();
    in_edx(magnitude() + 0x38000000UL);
}
