typedef struct { unsigned long low, high; unsigned short exponent; } Extended;
#define UNORDERED(n) (((n)->exponent & 0x7fff) == 0x7fff && (((n)->high << 1) | (n)->low) != 0)

int compare_extended_model(const Extended *left, const Extended *right);
#pragma aux compare_extended_model parm [eax] [edx] value [eax] modify exact [eax edx];
int compare_extended_model(const Extended *left, const Extended *right)
{
    unsigned short le = left->exponent, re = right->exponent;
    int order;
    if (UNORDERED(left) || UNORDERED(right)) return 2;
    if ((le ^ re) & 0x8000) {
        if (((le | re) & 0x7fff) == 0 && !(left->low | left->high | right->low | right->high))
            return 0;
        return (le & 0x8000) ? -1 : 1;
    }
    if (le != re) order = le < re ? -1 : 1;
    else if (left->high != right->high) order = left->high < right->high ? -1 : 1;
    else if (left->low != right->low) order = left->low < right->low ? -1 : 1;
    else return 0;
    return (le & 0x8000) ? -order : order;
}
