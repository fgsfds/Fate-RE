#include "rtdiff.h"

/* Watcom keeps both characters in the low and high bytes of BX. */
extern void left_in_bl(unsigned char);
#pragma aux left_in_bl = parm [bl] modify exact [];
extern void right_in_bh(unsigned char);
#pragma aux right_in_bh = parm [bh] modify exact [];
extern unsigned char folded_left(void);
#pragma aux folded_left = value [bl] modify exact [];
extern unsigned char folded_right(void);
#pragma aux folded_right = value [bh] modify exact [];
int stricmp(const char *left, const char *right)
{
    unsigned left_value, right_value;

    for (;;) {
        left_in_bl(*left);
        right_in_bh(*right);
        if (folded_left() >= 'A' && folded_left() <= 'Z')
            left_in_bl(folded_left() + ('a' - 'A'));
        if (folded_right() >= 'A' && folded_right() <= 'Z')
            right_in_bh(folded_right() + ('a' - 'A'));
        if (folded_left() != folded_right() || !folded_right())
            break;
        ++left;
        ++right;
    }
    left_value = 0;
    right_value = 0;
    ((unsigned char *)&left_value)[0] = folded_left();
    ((unsigned char *)&right_value)[0] = folded_right();
    left_value = difference_in_edx(left_value);
    right_value = number_in_eax(right_value);
    return difference_in_edx(left_number() - right_number());
}
