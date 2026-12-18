/* Pack two pairs of planar pixels for page presentation. */
unsigned short nextpage_planar_high_pair(const unsigned char *);
#pragma aux nextpage_planar_high_pair parm [esi] value [ax] modify exact [eax];
unsigned short nextpage_planar_high_pair(const unsigned char *source)
{
    union { unsigned short word; unsigned char byte[2]; } pair;
    pair.byte[0] = source[8];
    pair.byte[1] = source[12];
    return pair.word;
}

unsigned short nextpage_planar_low_pair(const unsigned char *);
#pragma aux nextpage_planar_low_pair parm [esi] value [ax] modify exact [eax];
unsigned short nextpage_planar_low_pair(const unsigned char *source)
{
    union { unsigned short word; unsigned char byte[2]; } pair;
    pair.byte[0] = source[0];
    pair.byte[1] = source[4];
    return pair.word;
}

unsigned long nextpage_planar_shift(unsigned long);
#pragma aux nextpage_planar_shift parm [eax] value [eax] modify exact [eax];
unsigned long nextpage_planar_shift(unsigned long value)
{
    return value << 16;
}
