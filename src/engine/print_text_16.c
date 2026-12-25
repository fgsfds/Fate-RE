// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Build's printext16. The graphics controller supplies the bit mask.
 * Read video memory before each write to prime the four plane latches.
 * Keep the original unprototyped calls and their integer promotions.
 * Plain char is unsigned in this Watcom profile, including glyph 255. */
extern char textfont[], smalltextfont[];
/* An aligned character reads the byte immediately after the eight masks. */
extern char pow2char[];

#ifndef FATE_WALL_UNIT
extern void koutp();
#pragma aux koutp = "out dx,al" parm [edx][eax] modify exact [];

/* The standalone function returns through the epilogue in wallscan.
 * WCC386 shares it automatically when both are in one translation unit. */
extern void finish_ega_text(void);
#pragma aux finish_ega_text aborts modify exact [];
extern void restore_ega_text_frame(void);
#pragma aux restore_ega_text_frame = "add esp,2ch" modify exact [];
#endif

extern long kinp();
#pragma aux kinp = "in al,dx" parm nomemory [edx] modify exact [eax];
extern void read_ega_latch();
#pragma aux read_ega_latch = "mov al,byte ptr [edi]" parm nomemory [edi] modify exact [eax];
extern void drawpixel();
#pragma aux drawpixel = "mov byte ptr [edi],al" parm [edi][eax] modify exact [];

void draw_ega_text(long xpos, long ypos, short col, short backcol, const char *name, char fontsize)
{
    long p, z, zz, charxsiz, daxpos;
    char ch, dat, mask;
    const char *fontptr;

    daxpos = xpos;
    koutp(0x3ce, 5);
    koutp(0x3cf, (kinp(0x3cf) & 0xfc) + 2);
    koutp(0x3ce, 8);

    /* Keep the promotion explicit for 10.5. Its byte comparison changes
     * the register allocation throughout the aligned glyph loop. */
#if __WATCOMC__ >= 1050
    if ((long)fontsize == 1) {
#else
    if (fontsize == 1) {
#endif
        fontptr = smalltextfont;
        charxsiz = 4;
    } else {
        fontptr = textfont;
        charxsiz = 8;
    }

    z = 0;
    while (name[z] != 0) {
        ch = name[z];
        z++;
        mask = pow2char[8 - (daxpos & 7)] - 1;
        p = ypos * 80 + (daxpos >> 3) + 0xa0000;

        if ((daxpos & 7) == 0) {
            for (zz = 0; zz < 8; zz++) {
                if (backcol >= 0) {
                    koutp(0x3cf, 0xff);
                    if (charxsiz == 4)
                        koutp(0x3cf, 0x7c);
                    read_ega_latch(p);
                    drawpixel(p, (long)backcol);
                }
                koutp(0x3cf, fontptr[((long)ch << 3) + zz]);
                if (charxsiz == 4)
                    koutp(0x3cf, 0x7c & fontptr[((long)ch << 3) + zz]);
                read_ega_latch(p);
                drawpixel(p, col);
                p += 80;
            }
        } else {
            /* A split glyph spans two adjacent bytes on each plane. */
            for (zz = 0; zz < 8; zz++) {
                if (backcol >= 0) {
                    if (charxsiz == 8) {
                        koutp(0x3cf, mask);
                        read_ega_latch(p);
                        drawpixel(p, backcol);
                        koutp(0x3cf, ~mask);
                        read_ega_latch(p + 1);
                        drawpixel(p + 1, backcol);
                    } else {
                        koutp(0x3cf, 0x7c >> (daxpos & 7));
                        read_ega_latch(p);
                        drawpixel(p, backcol);
                        koutp(0x3cf, 0x7c << (8 - (daxpos & 7)));
                        read_ega_latch(p + 1);
                        drawpixel(p + 1, backcol);
                    }
                }
                dat = fontptr[((long)ch << 3) + zz];
                if (charxsiz == 8) {
                    koutp(0x3cf, mask & (dat >> (daxpos & 7)));
                    read_ega_latch(p);
                    drawpixel(p, col);
                    koutp(0x3cf, (~mask) & (dat << (8 - (daxpos & 7))));
                    read_ega_latch(p + 1);
                    drawpixel(p + 1, col);
                } else {
                    koutp(0x3cf, (0x7c & dat) >> (daxpos & 7));
                    read_ega_latch(p);
                    drawpixel(p, col);
                    koutp(0x3cf, (0x7c & dat) << (8 - (daxpos & 7)));
                    read_ega_latch(p + 1);
                    drawpixel(p + 1, col);
                }
                p += 80;
            }
        }
        daxpos += charxsiz;
    }
    koutp(0x3ce, 5);
    koutp(0x3cf, kinp(0x3cf) & 0xfc);
#ifndef FATE_WALL_UNIT
    restore_ega_text_frame();
    finish_ega_text();
#endif
}
