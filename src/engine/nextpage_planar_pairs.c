/* Second pixel pair and destination stores for planar page packing. */
unsigned short nextpage_planar_high_second(const unsigned char *);
#pragma aux nextpage_planar_high_second parm [esi] value [bx] modify exact [ebx];
unsigned short nextpage_planar_high_second(const unsigned char *source)
{
    union { unsigned short word; unsigned char byte[2]; } pair;
    pair.byte[0] = source[24];
    pair.byte[1] = source[28];
    return pair.word;
}

unsigned short nextpage_planar_low_second(const unsigned char *);
#pragma aux nextpage_planar_low_second parm [esi] value [bx] modify exact [ebx];
unsigned short nextpage_planar_low_second(const unsigned char *source)
{
    union { unsigned short word; unsigned char byte[2]; } pair;
    pair.byte[0] = source[16];
    pair.byte[1] = source[20];
    return pair.word;
}

void nextpage_planar_store_first(unsigned long *, unsigned long);
#pragma aux nextpage_planar_store_first parm [edi] [eax] modify exact [];
void nextpage_planar_store_first(unsigned long *destination, unsigned long value)
{
    destination[-2] = value;
}

void nextpage_planar_store_second(unsigned long *, unsigned long);
#pragma aux nextpage_planar_store_second parm [edi] [ebx] modify exact [];
void nextpage_planar_store_second(unsigned long *destination, unsigned long value)
{
    destination[-1] = value;
}
