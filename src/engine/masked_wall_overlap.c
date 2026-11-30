/* Screen interval overlap precedes the retained wallfront call. Only
 * the checked comparisons link. Assembly owns the rejection branches
 * and loads the current scan from EBP for wallfront. */
extern long occluder_scan[], left_bound[], right_bound[];
extern int wallfront(long, long);
extern long as_eax(long);
#pragma aux as_eax = "" parm [eax] value [eax] modify exact [];
extern long as_esi(long);
#pragma aux as_esi = "" parm [esi] value [esi] modify exact [];
extern unsigned long as_ecx(unsigned long);
#pragma aux as_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long as_edx(long);
#pragma aux as_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux overlap_scan parm [eax] [ebx] [edi] value [eax];

int overlap_scan(long slot, unsigned long bounds_offset, long scan)
{
    long other = as_esi(occluder_scan[slot]);
    unsigned long other_offset = as_ecx(other * 4UL);
    long current_right = as_edx(*(long *)((char *)&right_bound + bounds_offset));
    if (current_right < *(long *)((char *)&left_bound + other_offset))
        return 1;
    if (as_eax(*(long *)((char *)&right_bound + other_offset)) < *(long *)((char *)&left_bound + bounds_offset))
        return 1;
    return wallfront(other, scan);
}
