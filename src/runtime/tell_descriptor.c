extern long lseek(int, long, int);
#pragma aux lseek modify exact [eax edx ebx];

long tell(int fd)
{
    return lseek(fd, 0, 1);
}
