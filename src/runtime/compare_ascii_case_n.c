#include "rtdiff.h"

/* The bounded comparison uses CX and one byte of stack scratch space. */
extern void left_in_cl(unsigned char);
#pragma aux left_in_cl = parm [cl] modify exact [];
extern unsigned char folded_left_cl(void);
#pragma aux folded_left_cl = value [cl] modify exact [];
extern unsigned char right_in_ch(unsigned char);
#pragma aux right_in_ch = parm [ch] value [ch] modify exact [];

int strnicmp(const char *left, const char *right, unsigned length)
{
    volatile unsigned char saved_right;
    unsigned char second;
    unsigned left_value, right_value;

check_length:
    if (!length)
        return 0;

    second = right_in_ch(*right);
    left_in_cl(*left);
    saved_right = second;
    if (folded_left_cl() >= 'A' && folded_left_cl() <= 'Z')
        left_in_cl(folded_left_cl() + ('a' - 'A'));
    second = right_in_ch(saved_right);
    if (second >= 'A' && second <= 'Z')
        saved_right = right_in_ch(second + ('a' - 'A'));
    second = right_in_ch(saved_right);
    if (folded_left_cl() != second) {
        left_value = 0;
        right_value = 0;
        ((unsigned char *)&left_value)[0] = folded_left_cl();
        ((unsigned char *)&right_value)[0] = second;
        left_value = difference_in_edx(left_value);
        right_value = number_in_eax(right_value);
        return difference_in_edx(left_number() - right_number());
    }
    if (!second)
        return 0;
    ++left;
    ++right;
    --length;
    goto check_length;
}
