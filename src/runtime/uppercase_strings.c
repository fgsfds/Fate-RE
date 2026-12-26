extern int toupper(int);
#pragma aux toupper modify exact [eax];

void uppercase_output(unsigned char *text)
{
    for (;;) {
        if (!*text)
            break;
        *text = (unsigned char)toupper(*text);
        ++text;
    }
}
