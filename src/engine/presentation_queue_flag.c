/* Read the high and low flag bits of a presentation queue entry. */
extern unsigned char presentation_flags[];
unsigned char presentation_high_flag(unsigned index);
#pragma aux presentation_high_flag parm routine [eax] value [dl] modify exact [edx];
unsigned char presentation_high_flag(unsigned index)
{
    return presentation_flags[index] & 0x80;
}
unsigned char presentation_low_flag(unsigned index);
#pragma aux presentation_low_flag parm routine [eax] value [dl] modify exact [edx];
unsigned char presentation_low_flag(unsigned index)
{
    return presentation_flags[index] & 0x7f;
}
