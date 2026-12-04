/* Real incoming register and source-pointer arguments. The pinned Watcom/x86 ABI
   represents a short as two little-endian, nontrapping bytes. */
typedef union {
    short word;
    unsigned char byte[2];
} PcmWord;

typedef char pcm_word_size[sizeof(PcmWord) == 2 ? 1 : -1];

short pcm_left_byte(long old, const unsigned char *source);
#pragma aux pcm_left_byte parm [eax] [esi] value [ax] modify exact [eax];
short pcm_left_byte(long old, const unsigned char *source)
{
    PcmWord sample;

    sample.word = (short)old;
    sample.byte[1] = source[0];
    return sample.word;
}

short pcm_right_byte(long old, const unsigned char *source);
#pragma aux pcm_right_byte parm [ebx] [esi] value [bx] modify exact [ebx];
short pcm_right_byte(long old, const unsigned char *source)
{
    PcmWord sample;

    sample.word = (short)old;
    sample.byte[1] = source[1];
    return sample.word;
}

short pcm_swapped_left_byte(long old, const unsigned char *source);
#pragma aux pcm_swapped_left_byte parm [eax] [esi] value [ax] modify exact [eax];
short pcm_swapped_left_byte(long old, const unsigned char *source)
{
    PcmWord sample;

    sample.word = (short)old;
    sample.byte[1] = source[1];
    return sample.word;
}

short pcm_swapped_right_byte(long old, const unsigned char *source);
#pragma aux pcm_swapped_right_byte parm [ebx] [esi] value [bx] modify exact [ebx];
short pcm_swapped_right_byte(long old, const unsigned char *source)
{
    PcmWord sample;

    sample.word = (short)old;
    sample.byte[1] = source[0];
    return sample.word;
}

