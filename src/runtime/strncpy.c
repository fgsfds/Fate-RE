char *strncpy(char *dst, const char *src, unsigned size)
{
    char *result = dst;
    goto check_count;
    do {
        char ch = *src;
        if (!ch)
            break;
        ++src;
        --size;
        *dst++ = ch;
check_count:
        ;
    } while (size);
    while (size) {
        --size;
        *dst++ = 0;
    }
    return result;
}
