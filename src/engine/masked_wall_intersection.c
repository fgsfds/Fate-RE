/* Signed screen bounds for the intersection of two overlapping scans.
 * Offsets are already scaled by the caller. The linker uses only the
 * matching instructions. Assembly retains the right-endpoint branch. */
extern volatile long left_bound[], right_bound[];

extern long as_eax(long);
#pragma aux as_eax = "" parm [eax] value [eax] modify exact [];
extern long as_edx(long);
#pragma aux as_edx = "" parm [edx] value [edx] modify exact [];
extern long as_ebx(long);
#pragma aux as_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long as_edi(long);
#pragma aux as_edi = "" parm [edi] value [edi] modify exact [];

#pragma aux intersection_left parm [ecx] [ebx] value [eax];
long intersection_left(unsigned long other_offset, unsigned long current_offset)
{
    long other = as_eax(*(volatile long *)((volatile char *)&left_bound + other_offset));
    long current = as_edx(*(volatile long *)((volatile char *)&left_bound + current_offset));
    return other > current ? other : current;
}

#pragma aux intersection_right parm [ecx] [edx] value [ecx];
long intersection_right(unsigned long other_offset, unsigned long current_offset)
{
    long other = as_ebx(*(volatile long *)((volatile char *)&right_bound + other_offset));
    long current = as_edi(*(volatile long *)((volatile char *)&right_bound + current_offset));
    return other < current ? other : current;
}
