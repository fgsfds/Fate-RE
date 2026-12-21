/* Advance palette fades and flash timers, then display the current palette. */
#include "vgapal.h"
#include "palfade.h"

extern long qsetmode;

void update_palette_fade(void)
{
    /* This declaration order keeps the timer rows in EBX, EDI and ESI. */
    long green, red, blue, changed, elapsed;

    red = 0;
    green = 0;
    blue = 0;
    changed = 0;
    elapsed = totalclock - fade_last_tick;

    fade_last_tick = totalclock;

    /* Display the current level before advancing either direction. */
    if (fade_out_active) {
        scale_fade_palette(fade_level);
        if (fade_level == 0)
            fade_out_active = 0;
        else {
            fade_level -= fade_speed * elapsed;
            if (fade_level < 0)
                fade_level = 0;
        }
        changed = 1;
    } else if (fade_in_active) {
        scale_fade_palette(fade_level);
        if (fade_level == 255)
            fade_in_active = 0;
        else {
            fade_level += fade_speed * elapsed;
            if (fade_level > 255)
                fade_level = 255;
        }
        changed = 1;
    }

    if (!changed && palette_red_ticks <= 0 && palette_green_ticks <= 0 && palette_blue_ticks <= 0)
        return;

    /* One tint row per ten ticks. The fourth row is the strongest. */
    if (palette_red_ticks > 0) {
        palette_red_ticks -= elapsed;
        if (palette_red_ticks < 0)
            palette_red_ticks = 0;
        red = palette_red_ticks / 10;
        if (red >= 4)
            red = 3;
    }
    if (palette_green_ticks > 0) {
        palette_green_ticks -= elapsed;
        if (palette_green_ticks < 0)
            palette_green_ticks = 0;
        green = palette_green_ticks / 10;
        if (green >= 4)
            green = 3;
    }
    if (palette_blue_ticks > 0) {
        palette_blue_ticks -= elapsed;
        if (palette_blue_ticks < 0)
            palette_blue_ticks = 0;
        blue = palette_blue_ticks / 10;
        if (blue >= 4)
            blue = 3;
    }

    /* Prefer red, then green, then blue when multiple tints are active. */
    if (red > 0 && qsetmode == 200) {
        wait_vertical_retrace(1);
        write_vga_palette(palette_red_fade + PALETTE_BYTES * red);
    } else if (green > 0 && qsetmode == 200) {
        wait_vertical_retrace(1);
        write_vga_palette(palette_green_fade + PALETTE_BYTES * green);
    } else if (blue > 0 && qsetmode == 200) {
        wait_vertical_retrace(1);
        write_vga_palette(palette_blue_fade + PALETTE_BYTES * blue);
    } else if (qsetmode == 200) {
        wait_vertical_retrace(1);
        write_vga_palette(brightness_palette);
    }
}
