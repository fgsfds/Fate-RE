/* Merge signed wall bounds with an existing occlusion profile.
 * The two volatile views bind to the same bound array. Watcom uses
 * separate displacement operands for the original read and write. */
extern short clip_profile[];
extern short sample_index(short);
#pragma aux sample_index = "" parm [si] value [si] modify exact [];
extern unsigned long profile_index(unsigned long);
extern unsigned long wall_index(unsigned long);
#ifdef MASKED_LOWER_BOUND
#define occlusion_merge merge_masked_wall_lower
#define wall_bound_read masked_lower_read
#define wall_bound_write masked_lower_write
#define needs_update(sample, bound) ((sample) < (bound))
#pragma aux profile_index = "" parm [edx] value [edx] modify exact [];
#pragma aux wall_index = "" parm [ebx] value [ebx] modify exact [];
#pragma aux merge_masked_wall_lower parm [ecx] [eax] [edi] value [eax];
#else
#define occlusion_merge merge_masked_wall_upper
#define wall_bound_read masked_upper_read
#define wall_bound_write masked_upper_write
#define needs_update(sample, bound) ((sample) > (bound))
#pragma aux profile_index = "" parm [ebx] value [ebx] modify exact [];
#pragma aux wall_index = "" parm [edx] value [edx] modify exact [];
#pragma aux merge_masked_wall_upper parm [ecx] [eax] [edi] value [eax];
#endif

extern volatile short wall_bound_read[], wall_bound_write[];

int occlusion_merge(unsigned long delta, int first, int last)
{
    int x;
    for (x = first; x <= last; ++x) {
        unsigned long read_offset = profile_index((delta + x) * 2UL);
        short sample = sample_index(*(const short *)((const char *)&clip_profile + read_offset));
        unsigned long write_offset = wall_index(x * 2UL);
        if (needs_update(sample, *(volatile short *)((volatile char *)&wall_bound_read + write_offset)))
            *(volatile short *)((volatile char *)&wall_bound_write + write_offset) = sample;
    }
    return x;
}
