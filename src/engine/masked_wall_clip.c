/* Masked-wall clipping setup between intersection and the retained fill or merge. */
extern volatile unsigned char occluder_kind[];
#pragma aux clip_kind parm [edx] value [dl];
unsigned char clip_kind(unsigned long slot)
{
    return occluder_kind[slot];
}

extern volatile long left_bound[], right_bound[];
#pragma aux covers_scan parm [edx] [eax] [ecx] value [eax];

int covers_scan(unsigned long offset, long left, long right)
{
    return left == *(volatile long *)((volatile char *)&left_bound + offset)
        && right == *(volatile long *)((volatile char *)&right_bound + offset);
}

extern short lower_bound[];
/* The original fill consumes the destination, byte count and zero in these registers. */
extern void prepare_fill(short *, unsigned long, unsigned long);
#pragma aux prepare_fill = "" parm [edi] [ecx] [eax] modify exact [];
#pragma aux clip_clear_setup parm [eax] [edi];

void clip_clear_setup(unsigned long first, unsigned long last)
{
    prepare_fill(&lower_bound[first], (last - first + 1UL) * sizeof(short), 0);
}

extern volatile short profile_offset[];
#pragma aux clip_profile_delta parm [ecx] [esi] value [ecx];

long clip_profile_delta(unsigned long slot_offset, unsigned long scan_offset)
{
    long origin = *(volatile short *)((volatile char *)&profile_offset + slot_offset);
    return origin - *(volatile long *)((volatile char *)&left_bound + scan_offset);
}
