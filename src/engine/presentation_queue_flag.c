/* Read the flags byte of a presentation queue entry. */
extern unsigned char presentation_flags[];
unsigned read_presentation_flag(unsigned index);
#pragma aux read_presentation_flag parm routine [eax] value [edx] modify exact [eax edx];
unsigned read_presentation_flag(unsigned index)
{
    return presentation_flags[index];
}
