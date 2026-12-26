extern void *memset(void *, int, unsigned);

/* One bit per possible delimiter, least significant bit first. */
const unsigned char _Bits[8] = {
    1U << 0, 1U << 1, 1U << 2, 1U << 3,
    1U << 4, 1U << 5, 1U << 6, 1U << 7
};

void __setbits(unsigned char *bits, const unsigned char *text)
{
    unsigned char ch;

    memset(bits, 0, 32);
    for (; (ch = *text) != 0; ++text)
        bits[ch >> 3] |= _Bits[ch & 7];
}
