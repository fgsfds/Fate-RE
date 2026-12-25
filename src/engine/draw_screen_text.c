// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* The early printext256 writes from the bottom right toward the top
 * left of each glyph. Font 1 uses the middle four columns. Plain char
 * is unsigned with this Watcom profile, including glyph 255. */
extern char textfont[], smalltextfont[];
#ifndef FATE_WALL_UNIT
extern char chainstat, pow2char[];
extern long ylookup[], pow2long[], frameplace, chainplace;
extern void koutp();
#pragma aux koutp = "out dx, al" parm [edx][eax] modify exact [];

/* The independent comparison object reaches the same RET 8 as wallscan. */
extern void finish_screen_text(void);
#pragma aux finish_screen_text aborts modify exact [];
extern void release_text_frame(void);
#pragma aux release_text_frame = "add esp,24h" modify exact [];
#endif

void draw_screen_text(long xpos, long ypos, short foreground, short background,
                      const char *text, char small)
{
    long cursor, i, column, row, width;
    char *font, *glyph;
    volatile char *pixels;

    cursor = xpos;
    if (small) {
        font = smalltextfont;
        width = 4;
    } else {
        font = textfont;
        width = 8;
    }

    if (chainstat) {
        /* The VGA sequencer selects one plane for each write. */
        koutp(0x3c4, 2);
        for (i = 0; text[i]; ++i) {
            glyph = &font[text[i] << 3];
            pixels = (char *)(ylookup[ypos + 7] + chainplace);
            for (row = 7; row >= 0; --row) {
                for (column = width - 1; column >= 0; --column) {
                    if (glyph[row] & pow2char[7 - small - column]) {
                        koutp(0x3c5, pow2long[(cursor + column - small) & 3]);
                        pixels[(cursor + column - small) >> 2] = (char)foreground;
                    } else if (background >= 0) {
                        koutp(0x3c5, pow2long[(cursor + column - small) & 3]);
                        pixels[(cursor + column - small) >> 2] = (char)background;
                    }
                }
                pixels -= ylookup[1];
            }
            cursor += width;
        }
    } else {
        for (i = 0; text[i]; ++i) {
            glyph = &font[text[i] << 3];
            pixels = (char *)(ylookup[ypos + 7] + (cursor - small) + frameplace);
            for (row = 7; row >= 0; --row) {
                for (column = width - 1; column >= 0; --column) {
                    if (glyph[row] & pow2char[7 - small - column])
                        pixels[column] = (char)foreground;
                    else if (background >= 0)
                        pixels[column] = (char)background;
                }
                pixels -= ylookup[1];
            }
            cursor += width;
        }
    }

#ifndef FATE_WALL_UNIT
    release_text_frame();
    finish_screen_text();
#endif
}
