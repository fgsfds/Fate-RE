/* These helpers are compiler-owned instruction slices, not call targets. */
typedef unsigned long AudioDword;
typedef unsigned short AudioWord;

extern void audio_stop_set_control(AudioDword *registers);
#pragma aux audio_stop_set_control parm [esi] modify exact [];
void audio_stop_set_control(AudioDword *registers)
{
    registers[7] = 0x8108UL;
    registers[5] = 0UL;
}

extern void audio_stop_set_selector(AudioDword *registers, AudioDword selector);
#pragma aux audio_stop_set_selector parm [esi] [eax] modify exact [];
void audio_stop_set_selector(AudioDword *registers, AudioDword selector)
{
    *(volatile AudioWord *)((volatile unsigned char *)registers + 0x22) = selector;
    *(volatile AudioDword *)registers = 0UL;
}
