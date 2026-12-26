/* Watcom widens both unsigned bytes before returning their difference. */
extern unsigned number_in_eax(unsigned);
#pragma aux number_in_eax = parm [eax] value [eax] modify exact [];

extern unsigned left_number(void);
#pragma aux left_number = value [edx] modify exact [];
extern unsigned right_number(void);
#pragma aux right_number = value [eax] modify exact [];
extern unsigned difference_in_edx(unsigned);
#pragma aux difference_in_edx = parm [edx] value [edx] modify exact [];
