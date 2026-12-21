#ifndef FATE_PALFADE_H
#define FATE_PALFADE_H

enum { PALETTE_BYTES = 256 * 3 };
#define FULL_BRIGHTNESS 255L

extern unsigned char saved_palette[PALETTE_BYTES], brightness_palette[PALETTE_BYTES];
extern unsigned char palette_red_fade[], palette_green_fade[], palette_blue_fade[];
extern long fade_level, fade_in_active, fade_out_active, fade_speed;
extern long palette_red_ticks, palette_green_ticks, palette_blue_ticks;
extern volatile unsigned long totalclock;
extern unsigned long fade_last_tick;

/* Scale restores EDX. The updater shares the table builder's return. */
extern void scale_fade_palette(long);
#pragma aux scale_fade_palette parm [eax] modify exact [eax];
extern void update_palette_fade(void);
#pragma aux update_palette_fade modify exact [eax];

#endif
