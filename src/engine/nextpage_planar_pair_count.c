extern long xdim;
unsigned long nextpage_planar_pair_count(void);
#pragma aux nextpage_planar_pair_count value [ecx] modify exact [ecx];
unsigned long nextpage_planar_pair_count(void)
{
    return (unsigned long)(xdim >> 3) >> 1;
}
