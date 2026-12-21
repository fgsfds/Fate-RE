/* Unsigned deltas preserve the original wrapping additions. */
#include "palfade.h"

void adjust_palette_red(unsigned long delta)
{
    palette_red_ticks += delta;
}

void adjust_palette_green(unsigned long delta)
{
    palette_green_ticks += delta;
}

void adjust_palette_blue(unsigned long delta)
{
    palette_blue_ticks += delta;
}
