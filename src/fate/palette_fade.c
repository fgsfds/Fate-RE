/* Keep the table builder, fade transitions, color timers and display
   update together. Watcom shares the loop and the return paths. */
#include "palfade.h"

#ifdef FATE_DOS_SHORT_NAMES
#include "fadetab.c"
#else
#include "palette_fade_tables.c"
#endif

extern void *memmove(void *destination, const void *source, unsigned count);

void capture_fade_palette(void)
{
    memmove(saved_palette, brightness_palette, PALETTE_BYTES);
    build_palette_fade_tables();
    fade_last_tick = totalclock;
}

void scale_fade_palette(long level)
{
    int i = 0;
    do {
        /* Watcom keeps the low 32 bits of the product, then shifts it right. */
        long scaled = (long)(saved_palette[i] * (unsigned long)level);
        ++i;
        brightness_palette[i - 1] = (unsigned char)(scaled >> 8);
    } while (i < (int)PALETTE_BYTES);
}

int palette_is_dimmed(void)
{
    return fade_level != FULL_BRIGHTNESS;
}

/* Watcom shares the loop and return across these transitions. */
#ifdef FATE_DOS_SHORT_NAMES
#include "fadeloop.c"
#include "palstart.c"
#include "fadeinen.c"
#else
#include "run_palette_fade.c"
#include "palette_fade_start.c"
#include "palette_fade_in_entry.c"
#endif

void reset_palette_fade(void)
{
    fade_speed = fade_in_active = fade_out_active = 0;
}

#ifdef FATE_DOS_SHORT_NAMES
#include "paladj.c"
#else
#include "palette_adjust.c"
#endif

#ifdef FATE_DOS_SHORT_NAMES
#include "fadeupd.c"
#else
#include "update_palette_fade.c"
#endif

void reset_palette_color_scales(void)
{
    palette_green_ticks = palette_blue_ticks = palette_red_ticks = 1;
}
