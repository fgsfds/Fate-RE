// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Room rendering. See docs/BUILD-SOURCE-REFERENCES.md. */
extern long beforedrawrooms, totalarea, windowx1, windowx2, windowy1, windowy2;
extern long globalposx, globalposy, globalposz, globalhoriz, xdimenscale, xdimscale;
extern long globaluclip, globaldclip, xdimen, ydimen, parallaxvisibility, visibility;
extern long globalpisibility, globalvisibility, globalhisibility, globalcisibility, xyaspect;
extern long totalclocklock, cosglobalang, singlobalang;
extern volatile long totalclock;
extern long stereofps, stereopage, stereowidth, ooption0, frameplace, chainnumpages;
extern unsigned long screen;
extern short numsectors, globalang, globalcursectnum, sintable[], startumost[], startdmost[];
extern short umost[], dmost[], numhits, numscans, numbunches, maskwallcnt, smostcnt;
extern short bunchfirst[], bunchlast[], thewall[], p2[];
extern long smostwallcnt, spritesortcnt;
extern char gotsector[], kensmessage[], engine_signature_failure[];
extern char tempbuf[], automapping, show2dwall[], pow2char[];

extern void updatesector(long, long, short *);
extern void scansector(short);
extern long bunchfront(long, long);
extern void drawalls(long);
extern int printf(const char *, ...);
extern void exit(int);
#ifndef FATE_ENGINE_UNIT
/* The shared return restores EBP, EDI and ESI and discards two arguments. */
extern void drawrooms_return(void);
#pragma aux drawrooms_return aborts modify exact [];
#endif

/* Fixed-point products and machine operations from the Build sources. */
extern long mulscale8(long, long);
#pragma aux mulscale8 = "imul ebx" "shrd eax, edx, 8" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long mulscale16(long, long);
#pragma aux mulscale16 = "imul ebx" "shrd eax, edx, 16" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern long mulscale24(long, long);
#pragma aux mulscale24 = "imul ebx" "shrd eax, edx, 24" \
    parm nomemory [eax] [ebx] modify exact [eax edx] value [eax];
extern void clearbuf(long, long, long);
#pragma aux clearbuf = "rep stosd" parm [edi] [ecx] [eax] modify exact [edi ecx];
extern void room_koutp(long, long);
#pragma aux room_koutp = "out dx, al" parm [edx] [eax] modify exact [];
extern void setvmode(long);
#pragma aux setvmode = "int 0x10" parm [eax];
extern unsigned long getkensmessagecrc(long);
#pragma aux getkensmessagecrc = "xor eax, eax" "mov ecx, 32" \
    "beg: mov edx, dword ptr [ebx+ecx*4-4]" "ror edx, cl" "adc eax, edx" \
    "bswap eax" "loop short beg" parm [ebx] modify exact [eax ebx ecx edx] value [eax];

void drawrooms(long x, long y, long z, short angle, long horizon, short sector)
{
    long i, order, scan, closest;
    short *upper, *lower;

    beforedrawrooms = 0;
    totalarea += (windowx2 + 1 - windowx1) * (windowy2 + 1 - windowy1);
    globalposx = x;
    globalposy = y;
    globalposz = z;
    globalang = angle & 2047;

    globalhoriz = mulscale16(horizon - 100, xdimenscale) + (ydimen >> 1);
    globaluclip = (0 - globalhoriz) * xdimscale;
    globaldclip = (ydimen - globalhoriz) * xdimscale;
    globalpisibility = mulscale16(parallaxvisibility, xdimenscale);
    globalvisibility = mulscale16(visibility, xdimenscale);
    globalhisibility = mulscale16(globalvisibility, xyaspect);
    globalcisibility = mulscale8(globalhisibility, 320);

    globalcursectnum = sector;
    totalclocklock = totalclock;
    cosglobalang = sintable[(globalang + 512) & 2047];
    singlobalang = sintable[globalang & 2047];

    if (stereofps != 0) {
        if (stereopage == 0) {
            globalposx += mulscale24(singlobalang, stereowidth);
            globalposy -= mulscale24(cosglobalang, stereowidth);
            if (ooption0 == 7)
                frameplace = screen;
        } else {
            globalposx -= mulscale24(singlobalang, stereowidth);
            globalposy += mulscale24(cosglobalang, stereowidth);
            if (ooption0 == 7)
                frameplace = screen + 65536;
        }
    }
    if (chainnumpages > 0)
        room_koutp(0x3c4, 2);

    clearbuf((long)gotsector, (numsectors + 31) >> 5, 0L);
    upper = &startumost[windowx1];
    lower = &startdmost[windowx1];
    i = xdimen - 1;
    do {
        umost[i] = upper[i] - windowy1;
        dmost[i] = lower[i] - windowy1;
        i--;
    } while (i != 0);
    umost[0] = upper[0] - windowy1;
    dmost[0] = lower[0] - windowy1;

    if (smostwallcnt < 0) {
        if (getkensmessagecrc((long)kensmessage) != 0x56c764d4) {
            setvmode(3);
            printf(engine_signature_failure);
            exit(0);
        }
    }
    numhits = xdimen;
    numscans = 0;
    numbunches = 0;
    maskwallcnt = 0;
    smostwallcnt = 0;
    smostcnt = 0;
    spritesortcnt = 0;
    updatesector(globalposx, globalposy, &globalcursectnum);
    scansector(globalcursectnum);

    while (numbunches > 0 && numhits > 0) {
        clearbuf((long)tempbuf, (numbunches + 3) >> 2, 0L);
        tempbuf[0] = 1;
        closest = 0;
        for (i = 1; i < numbunches; i++) {
            order = bunchfront(i, closest);
            if (order < 0)
                continue;
            tempbuf[i] = 1;
            if (order == 0) {
                tempbuf[closest] = 1;
                closest = i;
            }
        }

        /* Revisit incomparable bunches when a nearer candidate wins. */
        for (i = 0; i < numbunches; i++) {
            if (tempbuf[i])
                continue;
            order = bunchfront(i, closest);
            if (order < 0)
                continue;
            tempbuf[i] = 1;
            if (order == 0) {
                tempbuf[closest] = 1;
                closest = i;
                i = 0;
            }
        }
        drawalls(closest);
        if (automapping) {
            for (scan = bunchfirst[closest]; scan >= 0; scan = p2[scan])
                show2dwall[thewall[scan] >> 3] |= pow2char[thewall[scan] & 7];
        }
        numbunches--;
        bunchfirst[closest] = bunchfirst[numbunches];
        bunchlast[closest] = bunchlast[numbunches];
    }
#ifndef FATE_ENGINE_UNIT
    drawrooms_return();
#endif
}
