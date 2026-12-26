/* Adapted from Deer-RE e6ace45a for the Watcom DOS runtime. */
extern char **environ;
extern unsigned char *__env_mask;
extern char __far *_Envptr;
extern void *_nmalloc(unsigned);
extern void _nfree(void *);
extern void *memset(void *, int, unsigned);

void __setenvp(void)
{
    char __far *p;
    char __far *first;
    char *buf;
    char **env;
    unsigned len;
    unsigned count;

    if (environ != 0)
        return;
    count = 0;
    p = first = _Envptr;
    while (*p) {
        while (*p)
            ++p;
        ++count;
        ++p;
    }
    len = p - first;
    if (len == 0)
        len = 1;
    buf = _nmalloc(len);
    if (buf == 0)
        return;
    /* The vector ends in a null pointer followed by a byte per entry
       recording whether its string was allocated separately. */
    env = _nmalloc((count + 1) * sizeof(char *) + count);
    if (env != 0) {
        environ = env;
        count = 0;
        p = first;
        while (*p) {
            environ[count] = buf;
            while ((*buf++ = *p++) != '\0')
                ;
            ++count;
        }
        environ[count] = 0;
        __env_mask = (unsigned char *)&environ[count + 1];
        memset(__env_mask, 0, count);
    } else {
        _nfree(buf);
    }
}
