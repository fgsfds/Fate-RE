/* Advance palette fades and flash timers, then display the current palette. */
extern long fade_level, qsetmode;
extern volatile long totalclock;
extern long palette_fade_up, palette_fade_down, palette_fade_step, palette_fade_last_tick;
extern long palette_tint_a_ticks, palette_tint_b_ticks, palette_tint_c_ticks;
extern unsigned char palette_tint_a[], palette_tint_b[], palette_tint_c[], brightness_palette[];

extern void scale_fade_palette(long);
#pragma aux scale_fade_palette parm [eax] modify exact [eax edx];
extern void wait_vertical_retrace(long);
#pragma aux wait_vertical_retrace parm [ecx] modify exact [eax edx];
extern void write_vga_palette(unsigned char *);
#pragma aux write_vga_palette parm [esi] modify exact [eax ecx edx];

/* All exits share the register restore at the end of the fade table builder. */
extern void palette_fade_shared_return(void);
#pragma aux palette_fade_shared_return aborts modify exact [];

void update_palette_fade(void)
{
    /* This declaration order keeps the timer rows in EBX, EDI and ESI. */
    long green, red, blue, changed, elapsed;

    red = 0;
    green = 0;
    blue = 0;
    changed = 0;
    elapsed = totalclock - palette_fade_last_tick;

    palette_fade_last_tick = totalclock;

    /* Display the current level before advancing either direction. */
    if (palette_fade_down) {
        scale_fade_palette(fade_level);
        if (fade_level == 0)
            palette_fade_down = 0;
        else {
            fade_level -= palette_fade_step * elapsed;
            if (fade_level < 0)
                fade_level = 0;
        }
        changed = 1;
    } else if (palette_fade_up) {
        scale_fade_palette(fade_level);
        if (fade_level == 255)
            palette_fade_up = 0;
        else {
            fade_level += palette_fade_step * elapsed;
            if (fade_level > 255)
                fade_level = 255;
        }
        changed = 1;
    }

    if (!changed && palette_tint_a_ticks <= 0 && palette_tint_b_ticks <= 0 && palette_tint_c_ticks <= 0)
        palette_fade_shared_return();

    /* One tint row per ten ticks. The fourth row is the strongest. */
    if (palette_tint_a_ticks > 0) {
        palette_tint_a_ticks -= elapsed;
        if (palette_tint_a_ticks < 0)
            palette_tint_a_ticks = 0;
        red = palette_tint_a_ticks / 10;
        if (red >= 4)
            red = 3;
    }
    if (palette_tint_b_ticks > 0) {
        palette_tint_b_ticks -= elapsed;
        if (palette_tint_b_ticks < 0)
            palette_tint_b_ticks = 0;
        green = palette_tint_b_ticks / 10;
        if (green >= 4)
            green = 3;
    }
    if (palette_tint_c_ticks > 0) {
        palette_tint_c_ticks -= elapsed;
        if (palette_tint_c_ticks < 0)
            palette_tint_c_ticks = 0;
        blue = palette_tint_c_ticks / 10;
        if (blue >= 4)
            blue = 3;
    }

    /* Prefer red, then green, then blue when multiple tints are active. */
    if (red > 0 && qsetmode == 200) {
        wait_vertical_retrace(1);
        write_vga_palette(palette_tint_a + 768 * red);
    } else if (green > 0 && qsetmode == 200) {
        wait_vertical_retrace(1);
        write_vga_palette(palette_tint_b + 768 * green);
    } else if (blue > 0 && qsetmode == 200) {
        wait_vertical_retrace(1);
        write_vga_palette(palette_tint_c + 768 * blue);
    } else if (qsetmode == 200) {
        wait_vertical_retrace(1);
        write_vga_palette(brightness_palette);
    }
    palette_fade_shared_return();
}
