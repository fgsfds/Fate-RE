/* DOS function 41h expects the filename in DS:EDX. */
extern int dos_remove_file(const char *, const char *);
#pragma aux dos_remove_file = "mov ah,41h" "int 21h" "rcl eax,1" "ror eax,1" parm [eax] [edx] value [eax] modify exact [eax edx];
extern int set_dos_errno(int);
#pragma aux set_dos_errno modify exact [eax];

int remove_file_dos(const char *filename)
{
    int status = dos_remove_file(filename, filename);
    if (status < 0)
        return set_dos_errno(status & 0xffff);
    return 0;
}
