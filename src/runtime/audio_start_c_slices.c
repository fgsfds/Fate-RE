/* Instruction slices for the real-mode audio start sequence. */
typedef unsigned long AudioDword;

extern void audio_start_set_control(AudioDword *registers);
#pragma aux audio_start_set_control parm [esi] modify exact [];
void audio_start_set_control(AudioDword *registers)
{
    registers[7] = 0x8107UL;
    registers[5] = 0UL;
}
