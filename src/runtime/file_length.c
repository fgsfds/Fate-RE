extern long lseek(int, long, int);
#pragma aux lseek modify exact [eax edx ebx];
extern int initial_origin_in_ebx(int);
#pragma aux initial_origin_in_ebx = parm [ebx] value [ebx] modify exact [];
extern int descriptor_in_ecx(int);
#pragma aux descriptor_in_ecx = parm [ecx] value [ecx] modify exact [];
extern long position_in_esi(long);
#pragma aux position_in_esi = parm [esi] value [esi] modify exact [];
extern long position_in_edi(long);
#pragma aux position_in_edi = parm [edi] value [edi] modify exact [];
long filelength(int descriptor);
#pragma aux filelength modify exact [eax];
long filelength(int descriptor)
{
    int handle = descriptor_in_ecx(descriptor);
    int origin = initial_origin_in_ebx(1);
    long position = lseek(descriptor, 0, origin);
    long saved = position_in_esi(position);
    long length;
    if (position == -1)
        return position;
    length = position_in_edi(lseek(handle, 0, 2));
    lseek(handle, saved, 0);
    return length;
}
