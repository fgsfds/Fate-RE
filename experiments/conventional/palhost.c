/* Link test storage. The executable only requests the palette reset.
   The palette, presentation, mouse and VGA routines come from the library. */
#include "palfade.h"

unsigned char saved_palette[PALETTE_BYTES], brightness_palette[PALETTE_BYTES];
unsigned char palette_red_fade[4 * PALETTE_BYTES], palette_green_fade[4 * PALETTE_BYTES];
unsigned char palette_blue_fade[4 * PALETTE_BYTES];
#ifndef FATE_FRONTEND
long fade_level;
#endif
long fade_in_active, fade_out_active, fade_speed;
long palette_red_ticks, palette_green_ticks, palette_blue_ticks;
volatile unsigned long totalclock;
unsigned long fade_last_tick;
long qsetmode, dispatch_play;
unsigned char presentation_keys[256];
short presentation_mouse_x, presentation_mouse_y, presentation_buttons;
long presentation_previous_buttons;
char moustat;

extern void reset_palette_fade(void);

int main(void)
{
    fade_speed = 1;
    reset_palette_fade();
    return fade_in_active || fade_out_active || fade_speed;
}
