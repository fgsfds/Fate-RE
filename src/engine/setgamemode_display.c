// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* WCC386 10.0a emits the table and all eight display paths as one unit.
 * The bundled compiler supplies checked phases to the same setup. */
#define MAXTILES 4096
#define MAXPALOOKUPS 256

extern char parallaxtype, showinvisibility;
extern long xdim, ydim, parallaxyoffs, parallaxyscale, waloff[];
extern unsigned char video_backend;
extern short pskyoff[];
extern char *palookup[];
extern char show2dsector[], show2dsprite[], show2dwall[];
extern void clearbuf(long, long, long);
#pragma aux clearbuf = "rep stosd" parm [edi][ecx][eax] modify exact [edi ecx]

extern long *horizlookup, *horizlookup2, horizycent, xyaspect;
extern short searchstat, searchit, pskybits_fate;
extern short highlightcnt, pointhighlight, linehighlight;
extern unsigned char palette_loaded;
extern char automapping, chainstat;
extern long chainnumpages, chainplace, chainsiz, frameplace;
extern unsigned long screen;
extern long visibility, parallaxvisibility;
extern long ooption0, stereopixelwidth, stereowidth, stereofps;

extern void loadtables(void);
extern void load_palette_tables(void);
extern void reset_frame_timing(void);
extern void *kmalloc(unsigned);
extern int print_diagnostic(const char *, ...);
#pragma aux print_diagnostic "printf_" parm caller [] modify exact [eax]
extern void exit(int);
extern char out_of_memory_message[];
extern char screen_allocation_message_0[], screen_allocation_message_1[];
extern char screen_allocation_message_2[], screen_allocation_message_6[];
extern char screen_allocation_message_7[];

/* Keep EBX live only while clearing a slot. These register constraints
 * emit no instructions. The original loop uses ECX for the null pointer. */
extern long palette_bx(void);
#pragma aux palette_bx = "" value [ebx] modify exact [];
extern void preserve_palette_bx(long);
#pragma aux preserve_palette_bx = "" parm [ebx] modify exact [];

void setgamemode(char option, long daxdim, long daydim)
{
    long i;
    video_backend = option;
    xdim = daxdim;
    ydim = daydim;
    loadtables();
    horizlookup = (long *)kmalloc(ydim * 3 * sizeof(long));
    if (!horizlookup) {
        print_diagnostic(out_of_memory_message);
        exit(0);
    }
    horizlookup2 = (long *)kmalloc(ydim * 3 * sizeof(long));
    if (!horizlookup2) {
        print_diagnostic(out_of_memory_message);
        exit(0);
    }
    horizycent = (ydim * 3) >> 1;
    xyaspect = -1;
    pskyoff[0] = 0;
    pskybits_fate = 0;
    parallaxtype = 2;
    parallaxyoffs = 0;
    parallaxyscale = 65536;
    showinvisibility = 0;
    palette_loaded = 0;
    searchit = 0;
    searchstat = -1;
    for (i = 0; i < MAXPALOOKUPS; ++i) {
        long saved = palette_bx();
        palookup[i] = 0;
        preserve_palette_bx(saved);
    }

    clearbuf((long)&waloff[0], (long)MAXTILES, 0L);
    clearbuf((long)&show2dsector[0], 32L, 0L);
    clearbuf((long)&show2dsprite[0], 128L, 0L);
    clearbuf((long)&show2dwall[0], 256L, 0L);
    automapping = 0;
    pointhighlight = -1;
    linehighlight = -1;
    highlightcnt = 0;
    reset_frame_timing();
    visibility = 512;
    parallaxvisibility = 512;
    chainnumpages = 0;
    chainstat = 0;
    switch (video_backend) {
    case 0:
        chainsiz = (((xdim * ydim) >> 2) + 255) & ~255L;
        chainnumpages = 65536 / chainsiz;
        chainplace = 0xa0000;
        if (chainnumpages >= 2) chainstat = 1;
        if (chainnumpages == 1) {
            screen = (unsigned long)kmalloc(xdim * ydim);
            if (!screen) {
                print_diagnostic(screen_allocation_message_0);
                exit(0);
            }
            frameplace = (long)screen;
        }
        break;
    case 1:
        screen = (unsigned long)kmalloc((xdim + 8) * ydim);
        if (!screen) {
            print_diagnostic(screen_allocation_message_1);
            exit(0);
        }
        frameplace = (long)screen;
        break;
    case 2:
        screen = (unsigned long)kmalloc(xdim * ydim);
        if (!screen) {
            print_diagnostic(screen_allocation_message_2);
            exit(0);
        }
        frameplace = (long)screen;
        break;
    case 3: case 4: case 5:
        frameplace = 0xa0000;
        break;
    case 6:
        screen = (unsigned long)kmalloc(65536);
        if (!screen) {
            print_diagnostic(screen_allocation_message_6);
            exit(0);
        }
        frameplace = (long)screen;
        ooption0 = video_backend;
        video_backend = 2;
        stereofps = 1;
        stereowidth = 32768;
        stereopixelwidth = 32;
        break;
    case 7:
        screen = (unsigned long)kmalloc(131072);
        if (!screen) {
            print_diagnostic(screen_allocation_message_7);
            exit(0);
        }
        frameplace = (long)screen;
        ooption0 = video_backend;
        video_backend = 2;
        stereofps = 1;
        stereowidth = 32768;
        stereopixelwidth = 32;
        break;
    }
    load_palette_tables();
}
