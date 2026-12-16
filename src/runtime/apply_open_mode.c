extern unsigned long get_io_mode(unsigned);
#pragma aux get_io_mode parm [eax] value [eax] modify exact [eax];
extern int isatty(unsigned);
#pragma aux isatty parm [eax] value [eax] modify exact [eax];
extern unsigned default_file_mode;
extern void set_io_mode(unsigned, unsigned long);
#pragma aux set_io_mode parm [eax] [edx] modify exact [eax];
unsigned apply_open_mode(unsigned handle, unsigned access, unsigned flags);
#pragma aux apply_open_mode parm [edi] [ebx] [esi] value [eax] modify exact [eax edx];
unsigned apply_open_mode(unsigned handle, unsigned access, unsigned flags)
{
    unsigned long mode = get_io_mode(handle) & 0xffffff3cUL;
    if (isatty(handle)) mode |= 0x2000;
    access &= 0x7f;
    if (access == 2) mode |= 3;
    if (access == 0) mode |= 1;
    if (access == 1) mode |= 2;
    if (flags & 0x10) mode |= 0x80;
    if (((flags >> 8) & 3) ? ((flags >> 8) & 2) : default_file_mode == 0x200) mode |= 0x40;
    set_io_mode(handle, mode);
    return handle;
}
