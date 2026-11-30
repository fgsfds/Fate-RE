/* Sample the masked-wall animation and compute the counts used by the
 * original string stores. Empty auxiliaries describe live registers. */
extern volatile short scan_wall[];
extern volatile unsigned short picture;
extern long scan_in_ebp(void);
#pragma aux scan_in_ebp = "" value [ebp] modify exact [];
extern long tile_in_eax(void);
#pragma aux tile_in_eax = "" value [eax] modify exact [];
extern long animateoffs(long, long);
#pragma aux animateoffs parm [eax] [edx] value [eax] modify exact [eax ecx edx];

void animate_wall_tile(void)
{
    long wall_index = scan_wall[scan_in_ebp()];
    unsigned short step = (unsigned short)animateoffs(tile_in_eax(), wall_index + 16384);
    picture += step;
}

extern unsigned char count_in_cl(void);
#pragma aux count_in_cl = "" value [cl] modify exact [];
extern unsigned char tail_in_bl(void);
#pragma aux tail_in_bl = "" value [bl] modify exact [];
extern unsigned long in_ecx(unsigned long);
#pragma aux in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long in_ebx(unsigned long);
#pragma aux in_ebx = "" parm [ebx] value [ebx] modify exact [];
extern void fill_lengths(unsigned long, unsigned long);
#pragma aux fill_lengths = "" parm [ebx] [ecx] modify exact [];

#pragma aux short_clear parm [ecx] value [eax];
int short_clear(unsigned long count)
{
    return count < 4;
}

int odd_short_clear(void)
{
    return (count_in_cl() & 1) != 0;
}

#pragma aux half_clear parm [ecx] value [ecx];
unsigned long half_clear(unsigned long count)
{
    return count >> 1;
}

#pragma aux less_byte parm [ecx] value [ecx];
unsigned long less_byte(unsigned long count)
{
    return count - 1;
}

#pragma aux less_word parm [ecx] value [ecx];
unsigned long less_word(unsigned long count)
{
    return count - 2;
}

#pragma aux remaining_lengths parm [ecx];
void remaining_lengths(unsigned long count)
{
    unsigned long tail = in_ebx(count);
    unsigned long dwords = in_ecx(count >> 2);
    fill_lengths(tail, dwords);
}

int has_tail_word(void)
{
    return (tail_in_bl() & 2) != 0;
}
int has_tail_byte(void)
{
    return (tail_in_bl() & 1) != 0;
}
