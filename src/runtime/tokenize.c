/* The near-string runtime keeps one continuation pointer. */
static char *nexttok = 0;
extern const unsigned char _Bits[];
extern void __setbits(unsigned char *, const unsigned char *);

#define IS_DELIMITER(c) (bits[(c) >> 3] & _Bits[(c) & 7])

char *strtok(char *text, const char *separators)
{
    unsigned char bits[32];
    unsigned ch;
    char *p;

    if (!text) {
        text = nexttok;
        if (!text)
            return 0;
    }
    __setbits(bits, separators);
    for (; (ch = *text) != 0; ++text) {
        if (!IS_DELIMITER(ch))
            break;
    }
    if (!ch)
        return 0;
    for (p = text; (ch = *p) != 0; ++p) {
        if (IS_DELIMITER(ch)) {
            *p++ = 0;
            nexttok = p;
            return text;
        }
    }
    nexttok = 0;
    return text;
}
