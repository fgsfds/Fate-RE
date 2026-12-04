/* Convert a sine-table phase into the random floor-kick velocity. */
extern short sine_table[2048];
int moving_sprite_kick_velocity(unsigned long);
#pragma aux moving_sprite_kick_velocity parm [eax] value [eax] modify exact [eax];
int moving_sprite_kick_velocity(unsigned long phase)
{
    return (int)sine_table[phase & 2047UL] >> 4;
}
