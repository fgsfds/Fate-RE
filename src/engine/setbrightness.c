// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Fate writes the VGA DAC directly. See docs/BUILD-SOURCE-REFERENCES.md. */
extern long current_brightness, brightness_video_mode;
extern char *palookup[];
extern unsigned char brightness_table[16][64];

#ifndef FATE_ENGINE_UNIT
/* The original koutp contract uses both full registers. */
extern void koutp(unsigned port, int value);
#pragma aux koutp = "out dx,al" parm [edx] [eax] modify exact [];

/* Both paths transfer to the common frame release in the engine. */
extern void finish_ega_brightness(void);
#pragma aux finish_ega_brightness aborts modify exact [];
extern void finish_rgb_brightness(void);
#pragma aux finish_rgb_brightness aborts modify exact [];
#endif

/* Keep the blue table index in EAX. */
extern long blue_row(long);
#pragma aux blue_row = "" parm [eax] value [eax] modify exact [];

void setbrightness(long level, const unsigned char *rgb)
{
    long i, j, intensity, shade;
    unsigned char *dest;

    current_brightness = level & 255;
    if (current_brightness < 0)
        current_brightness = 0;
    if (current_brightness > 15)
        current_brightness = 15;

    /* With shared returns, explicitly separate the intensity shift and
       form the DAC lookup as a byte offset into the full table. */
    if (brightness_video_mode == 7) {
        /* The final stride can pass the end of the 32 by 256 table. */
        for (i = 0; i < 256; i++) {
#ifdef FATE_ENGINE_UNIT
            intensity = rgb[i * 3] + rgb[i * 3 + 1] + rgb[i * 3 + 2];
            intensity >>= 1;
#else
            intensity = (rgb[i * 3] + rgb[i * 3 + 1] + rgb[i * 3 + 2]) >> 1;
#endif
            dest = (unsigned char *)palookup[0] + i;
            for (j = 0; j < 32; j++) {
                shade = ((31 - j) * intensity) >> 7;
                if (shade > 15)
                    shade = 15;
                *dest = shade;
                dest = (unsigned char *)((unsigned long)dest + 256);
            }
        }

        /* Red steps across the grid. Blue changes once per row. */
        koutp(0x3c8, 0);
        for (j = 0; j < 16; j++)
            for (i = 0; i < 16; i++) {
                koutp(0x3c9, brightness_table[current_brightness][i << 2]);
                koutp(0x3c9, 0);
                koutp(0x3c9, brightness_table[current_brightness][blue_row(j) << 2]);
            }
#ifdef FATE_ENGINE_UNIT
        return;
#else
        finish_ega_brightness();
#endif
    }

    koutp(0x3c8, 0);
    for (i = 0; i < 768; i++)
#ifdef FATE_ENGINE_UNIT
        koutp(0x3c9, *((unsigned char *)&brightness_table + rgb[i] + (current_brightness << 6)));
#else
        koutp(0x3c9, brightness_table[current_brightness][rgb[i]]);
#endif
#ifndef FATE_ENGINE_UNIT
    finish_rgb_brightness();
#endif
}
