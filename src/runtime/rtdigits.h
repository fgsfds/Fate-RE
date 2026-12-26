/* Each runtime module keeps a private, CS-relative alphabet before its code. */
static const char __based(__segname("_CODE")) Alphabet[] = "0123456789abcdefghijklmnopqrstuvwxyz";

/* These Watcom constraints emit no instructions. The compiler uses unsigned
 * DIV for %, with the dividend and then the quotient in EAX. The divisor
 * lives in a reused stack slot addressed through EBX. */
extern unsigned *divisor_slot(unsigned *, unsigned);
#pragma aux divisor_slot = parm [ebx] [eax] value [ebx] modify exact [];
extern unsigned value_in_eax(void);
#pragma aux value_in_eax = value [eax] modify exact [];
