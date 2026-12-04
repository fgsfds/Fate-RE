/* Masked-wall portal setup and signed clipping. The production frame and
 * wallmost calls stay in assembly. EBP carries the selected scan. */
typedef struct {
    unsigned long wall_range;
    long ceiling;
    long floor;
} Heights;
typedef struct {
    unsigned char to_next_sector[12];
    short next_sector;
} WallLink;
typedef struct {
    Heights heights;
    unsigned char suffix[28];
} Sector;
extern Sector sectors[];

extern long as_ecx(long);
#pragma aux as_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long as_edx(long);
#pragma aux as_edx = "" parm [edx] value [edx] modify exact [];
extern long as_esi(long);
#pragma aux as_esi = "" parm [esi] value [esi] modify exact [];

#pragma aux portal_ceiling parm [ebx] [eax] value [edx];
long portal_ceiling(const volatile Heights *front, const volatile Heights *back)
{
    long a = as_ecx(front->ceiling);
    long b = as_edx(back->ceiling);
    if (b <= a)
        b = as_edx(a);
    return b;
}

#pragma aux portal_floor parm [eax] [ebx] value [edx];
long portal_floor(const volatile Heights *back, const volatile Heights *front)
{
    long b = as_edx(back->floor);
    long a = as_esi(front->floor);
    return b < a ? b : a;
}

#pragma aux portal_next_sector parm [edi] value [eax];
Sector *portal_next_sector(const volatile WallLink *wall)
{
    return &sectors[as_edx(wall->next_sector)];
}

extern volatile short scan_sector[], scan_wall[];
extern long scan_in_ebp(void);
#pragma aux scan_in_ebp = "" value [ebp] modify exact [];

#pragma aux masked_scan_sector value [eax];
long masked_scan_sector(void)
{
    return scan_sector[scan_in_ebp()];
}

#pragma aux masked_scan_wall value [edi];
long masked_scan_wall(void)
{
    return scan_wall[scan_in_ebp()];
}

extern volatile long left_bound[], right_bound[];
extern unsigned long as_scan_offset(unsigned long);
#pragma aux as_scan_offset = "" parm [esi] value [esi] modify exact [];
/* Separate volatile views share each destination address at link time. */
extern volatile short portal_upper_sample[], portal_upper_read[], portal_upper_write[];
extern short as_bx(short);
#pragma aux as_bx = "" parm [bx] value [bx] modify exact [];
extern unsigned long as_word_offset(unsigned long);
#pragma aux as_word_offset = "" parm [edx] value [edx] modify exact [];
#pragma aux merge_portal_upper value [eax];

int merge_portal_upper(void)
{
    int x;
    for (x = left_bound[scan_in_ebp()];
         x <= *(volatile long *)((volatile char *)&right_bound + as_scan_offset(scan_in_ebp() * 4UL));
         ++x) {
        unsigned long offset = as_word_offset(2UL * x);
        short sample = as_bx(*(volatile short *)((volatile char *)&portal_upper_sample + offset));
        if (sample > *(volatile short *)((volatile char *)&portal_upper_read + offset))
            *(volatile short *)((volatile char *)&portal_upper_write + offset) = sample;
    }
    return x;
}

extern volatile short portal_lower_sample[], portal_lower_read[], portal_lower_write[];
#pragma aux merge_portal_lower parm [esi] value [eax];

int merge_portal_lower(unsigned long scan_offset)
{
    int x;
    for (x = *(volatile long *)((volatile char *)&left_bound + scan_offset);
         x <= right_bound[scan_in_ebp()]; ++x) {
        unsigned long offset = as_word_offset(2UL * x);
        short sample = as_bx(*(volatile short *)((volatile char *)&portal_lower_sample + offset));
        if (sample < *(volatile short *)((volatile char *)&portal_lower_read + offset))
            *(volatile short *)((volatile char *)&portal_lower_write + offset) = sample;
    }
    return x;
}
