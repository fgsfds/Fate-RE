// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Top-down editor view. Built after the grid to share the line return. */
#include "bgeom.h"
#include "bsprite.h"

extern long numframes;
extern short editstatus, numwalls, numsectors, headspritesect[], nextspritesect[];
extern short linehighlight, pointhighlight, highlightcnt, sintable[];
extern char show2dsprite[], show2dwall[];
extern void faketimerhandler(void);

#pragma aux mulscale11 = "imul ebx" "shrd eax,edx,11" \
    parm nomemory [eax][ebx] modify exact [eax edx];

/* Watcom 10.5 narrows these comparisons unless the promotion is
 * explicit. Leave the initial editstatus == 0 checks at word width. */
#if __WATCOMC__ >= 1050
#define EDITOR_TEST(value) ((long)(value))
#else
#define EDITOR_TEST(value) (value)
#endif

void draw2dscreen(long posxe, long posye, short ange, long zoome, short gride)
{
    walltype *wal;
    long i, j, k, xp1, yp1, xp2, yp2, templong;
    char col;

    if (qsetmode == 200) return;

    if (editstatus == 0)
    {
        faketimerhandler();
        clear2dscreen();

        faketimerhandler();
        draw2dgrid(posxe,posye,ange,zoome,gride);
    }

    /* Draw each shared edge once, preferring the visible side. */
    faketimerhandler();
    for(i=numwalls-1,wal=&wall[i];i>=0;i--,wal--)
    {
        if (editstatus == 0)
        {
            if ((show2dwall[i>>3]&pow2char[i&7]) == 0) continue;
            j = wal->nextwall;
            if ((j >= 0) && (i > j))
                if ((show2dwall[j>>3]&pow2char[j&7]) > 0) continue;
        }
        else
        {
            j = wal->nextwall;
            if ((j >= 0) && (i > j)) continue;
        }

        if (j < 0)
        {
            col = 7;
            if (i == linehighlight) col += ((numframes&2)<<2);
        }
        else
        {
            col = 4;
            if (EDITOR_TEST(wal->cstat & 1) != 0) col = 5;
            if ((i == linehighlight) || ((linehighlight >= 0) && (i == wall[linehighlight].nextwall)))
                col += ((numframes&2)<<2);
        }

        xp1 = mulscale14(wal->x-posxe,zoome);
        yp1 = mulscale14(wal->y-posye,zoome);
        xp2 = mulscale14(wall[wal->point2].x-posxe,zoome);
        yp2 = mulscale14(wall[wal->point2].y-posye,zoome);

        if (EDITOR_TEST(wal->cstat & 64) > 0)
        {
            if (klabs(xp2-xp1) >= klabs(yp2-yp1))
            {
                drawline16(320+xp1,200+yp1+1,320+xp2,200+yp2+1,col);
                drawline16(320+xp1,200+yp1-1,320+xp2,200+yp2-1,col);
            }
            else
            {
                drawline16(320+xp1+1,200+yp1,320+xp2+1,200+yp2,col);
                drawline16(320+xp1-1,200+yp1,320+xp2-1,200+yp2,col);
            }
            col += 8;
        }
        drawline16(320+xp1,200+yp1,320+xp2,200+yp2,col);

        if ((zoome >= 256) && (EDITOR_TEST(editstatus) == 1))
            if (((320+xp1) >= 2) && ((320+xp1) <= 637))
                if (((200+yp1) >= 2) && ((200+yp1) <= ydim16-3))
                {
                    col = 2;
                    if (i == pointhighlight) col += ((numframes&2)<<2);
                    else if ((highlightcnt > 0) && (EDITOR_TEST(editstatus) == 1))
                    {
                        if (show2dwall[i>>3]&pow2char[i&7])
                            col += ((numframes&2)<<2);
                    }

                    templong = (mul5(200+yp1)<<7)+(320+xp1)+pageoffset;
                    setcolor16((long)col);
                    drawpixel16(templong-2-1280);
                    drawpixel16(templong-1-1280);
                    drawpixel16(templong+0-1280);
                    drawpixel16(templong+1-1280);
                    drawpixel16(templong+2-1280);

                    drawpixel16(templong-2+1280);
                    drawpixel16(templong-1+1280);
                    drawpixel16(templong+0+1280);
                    drawpixel16(templong+1+1280);
                    drawpixel16(templong+2+1280);

                    drawpixel16(templong-2-640);
                    drawpixel16(templong-2+0);
                    drawpixel16(templong-2+640);

                    drawpixel16(templong+2-640);
                    drawpixel16(templong+2+0);
                    drawpixel16(templong+2+640);
                }
    }
    faketimerhandler();

    /* Sprite markers and their facing arrows follow the wall pass. */
    if ((zoome >= 256) || (editstatus == 0))
        for(i=0;i<numsectors;i++)
            for(j=headspritesect[i];j>=0;j=nextspritesect[j])
                if ((EDITOR_TEST(editstatus) == 1) || (show2dsprite[j>>3]&pow2char[j&7]))
                {
                    col = 3;
                    if (EDITOR_TEST(sprite[j].cstat & 1) > 0) col = 5;
                    if (EDITOR_TEST(editstatus) == 1)
                    {
                        if (j+16384 == pointhighlight)
                            col += ((numframes&2)<<2);
                        else if ((highlightcnt > 0) && (EDITOR_TEST(editstatus) == 1))
                        {
                            if (show2dsprite[j>>3]&pow2char[j&7])
                                col += ((numframes&2)<<2);
                        }
                    }

                    xp1 = mulscale14(sprite[j].x-posxe,zoome);
                    yp1 = mulscale14(sprite[j].y-posye,zoome);
                    if (((320+xp1) >= 2) && ((320+xp1) <= 637))
                        if (((200+yp1) >= 2) && ((200+yp1) <= ydim16-3))
                        {
                            templong = (mul5(200+yp1)<<7)+(320+xp1)+pageoffset;
                            setcolor16((long)col);
                            drawpixel16(templong-1-1280);
                            drawpixel16(templong+0-1280);
                            drawpixel16(templong+1-1280);

                            drawpixel16(templong-1+1280);
                            drawpixel16(templong+0+1280);
                            drawpixel16(templong+1+1280);

                            drawpixel16(templong-2-640);
                            drawpixel16(templong-2+0);
                            drawpixel16(templong-2+640);

                            drawpixel16(templong+2-640);
                            drawpixel16(templong+2+0);
                            drawpixel16(templong+2+640);

                            drawpixel16(templong+1+640);
                            drawpixel16(templong-1+640);
                            drawpixel16(templong+1-640);
                            drawpixel16(templong-1-640);

                            xp2 = mulscale11(sintable[(sprite[j].ang+2560)&2047],zoome) / 768;
                            yp2 = mulscale11(sintable[(sprite[j].ang+2048)&2047],zoome) / 768;

                            if (EDITOR_TEST(sprite[j].cstat & 256) > 0)
                            {
                                if (((sprite[j].ang+256)&512) == 0)
                                {
                                    drawline16(320+xp1,200+yp1-1,320+xp1+xp2,200+yp1+yp2-1,col);
                                    drawline16(320+xp1,200+yp1+1,320+xp1+xp2,200+yp1+yp2+1,col);
                                }
                                else
                                {
                                    drawline16(320+xp1-1,200+yp1,320+xp1+xp2-1,200+yp1+yp2,col);
                                    drawline16(320+xp1+1,200+yp1,320+xp1+xp2+1,200+yp1+yp2,col);
                                }
                                col += 8;
                            }
                            drawline16(320+xp1,200+yp1,320+xp1+xp2,200+yp1+yp2,col);
                        }
                }

    /* The player arrow is independent of sprite visibility. */
    faketimerhandler();
    xp1 = mulscale11(sintable[(ange+2560)&2047],zoome) / 768;
    yp1 = mulscale11(sintable[(ange+2048)&2047],zoome) / 768;
    drawline16(320+xp1,200+yp1,320-xp1,200-yp1,15);
    drawline16(320+xp1,200+yp1,320+yp1,200-xp1,15);
    drawline16(320+xp1,200+yp1,320-yp1,200+xp1,15);
}

#undef EDITOR_TEST
