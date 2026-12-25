extern unsigned strlen(const char *text);
extern char *strupr(char *text);
/* The two Watcom string helpers preserve the caller's segment registers. */
#pragma aux strlen modify exact [eax];
#pragma aux strupr modify exact [eax];

void trim_and_uppercase(char *text)
{
    int length = strlen(text);
    if (length > 0) {
        int index = length - 1;
        for (;;) {
            char *end = text + index;
            if ((int)(unsigned char)*end != ' ' || index <= 0)
                break;
            --index;
            *end = 0;
        }
        strupr(text);
    }
}
