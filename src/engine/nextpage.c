// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Frame presentation. See docs/BUILD-SOURCE-REFERENCES.md for the
 * historical ENGINE.C and PRAGMAS.H controls. */
#include "vgaport.h"

#define MAXPERMS 512
typedef unsigned char Byte;
#pragma pack(1)
typedef struct {
    long sx, sy, z;
    short angle, tile;
    signed char shade;
    Byte palette, flags, pagesleft;
    long x1, y1, x2, y2;
} PermanentSprite;
#pragma pack()

extern long qsetmode, pageoffset, stereofps, ooption0;
#ifndef FATE_ENGINE_UNIT
extern Byte *screen, *frameplace;
#endif
extern long stereopage, stereopixelwidth;
extern long permtail, permhead, numpages;
extern PermanentSprite permfifo[MAXPERMS];
extern Byte video_backend;
#ifndef FATE_ENGINE_UNIT
extern Byte chainstat;
#endif
extern long chainplace, chainsiz, chainnumpages;
extern long page, xdim, ydim;
extern long origbuffermode, buffermode, transarea, totalarea;
extern volatile long totalclock;
extern long lastageclock, beforedrawrooms, numframes;

extern void draw_rotated_sprite(long, long, long, short, short, signed char,
                                Byte, Byte, long, long, long, long);
extern void stereoblit(long, Byte *);
extern void present_regions(long);
#ifndef FATE_ENGINE_UNIT
extern void select_vesa_draw_page(long);
#endif
extern void faketimerhandler(void);
extern void agecache(void);
extern void limitrate(void);
extern void chainblit(Byte *, Byte *, long);
extern void redblueblit(Byte *, Byte *, long);
extern void copybuf(Byte *, Byte *, long);

/* Preserve the full EDX port and EAX index used for the planar writes.
 * Both register constraints emit no instructions. Watcom supplies OUT. */
extern unsigned plane_port(unsigned port);
#pragma aux plane_port = parm [edx] value [edx] modify exact [];

/* The retrace and pixel loops follow the Build PRAGMAS.H helpers. */
#pragma aux limitrate = \
    "mov dx, 0x3da" \
    "wait1: in al, dx" \
    "test al, 8" \
    "jnz wait1" \
    "wait2: in al, dx" \
    "test al, 8" \
    "jz wait2" \
    modify exact [eax edx];

#pragma aux chainblit = \
    "shr ecx, 1" \
    "jnc prebeg" \
    "mov al, byte ptr [esi+8]" \
    "mov ah, byte ptr [esi+12]" \
    "shl eax, 16" \
    "mov al, byte ptr [esi]" \
    "mov ah, byte ptr [esi+4]" \
    "mov dword ptr [edi], eax" \
    "add esi, 16" \
    "add edi, 4" \
    "test ecx, ecx" \
    "prebeg: jz endit" \
    "beg: mov al, byte ptr [esi+8]" \
    "mov bl, byte ptr [esi+24]" \
    "mov ah, byte ptr [esi+12]" \
    "mov bh, byte ptr [esi+28]" \
    "shl eax, 16" \
    "add edi, 8" \
    "shl ebx, 16" \
    "mov al, byte ptr [esi]" \
    "mov bl, byte ptr [esi+16]" \
    "mov ah, byte ptr [esi+4]" \
    "mov bh, byte ptr [esi+20]" \
    "add esi, 32" \
    "mov dword ptr [edi-8], eax" \
    "dec ecx" \
    "mov dword ptr [edi-4], ebx" \
    "jnz beg" \
    "endit:" \
    parm [esi][edi][ecx] \
    modify exact [eax ebx ecx esi edi];

#pragma aux redblueblit = \
    "xor ecx, ecx" \
    "begblit: mov eax, dword ptr [edx+ecx]" \
    "shl eax, 4" \
    "add eax, dword ptr [ebx+ecx]" \
    "mov dword ptr [ecx+0xa0000], eax" \
    "add ecx, 4" \
    "cmp ecx, esi" \
    "jb begblit" \
    parm [ebx][edx][esi] \
    modify exact [eax ecx];

#pragma aux copybuf = \
    "rep movsd" \
    parm [esi][edi][ecx] \
    modify exact [ecx esi edi];

#define DRAW(i) draw_rotated_sprite( \
    permfifo[i].sx, permfifo[i].sy, permfifo[i].z, permfifo[i].angle, \
    permfifo[i].tile, permfifo[i].shade, permfifo[i].palette, permfifo[i].flags, \
    permfifo[i].x1, permfifo[i].y1, permfifo[i].x2, permfifo[i].y2)
#define NEXT(i) (((i) + 1) & (MAXPERMS - 1))
#define VGA ((Byte *)0xa0000)

#ifndef FATE_ENGINE_UNIT
/* The original code jumps to a shared six-register return after the
 * two local pointers are discarded. */
extern void finish_page(void);
#pragma aux finish_page aborts modify exact [];
extern void release_page_frame(void);
#pragma aux release_page_frame = "add esp,8" modify exact [];
#endif

/* Register constraints only. These identities emit no instructions. */
extern long in_eax(long);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];

extern Byte *in_ebx(Byte *);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];

/* The 10.0a build uses this function as one object. With the bundled
 * compiler the guard and index passes preserve the dispatch order.
 * Each pass implements all six backends and the same queue operations. */
#if defined(PAGE_GUARD)
#define nextpage nextpage_guard
#define TRANS_COST in_eax(transarea << 3)
#else
#define TRANS_COST (transarea << 3)
#endif

#if defined(PAGE_INDEX)
#define nextpage nextpage_index
extern Byte in_al(Byte);
#pragma aux in_al = parm [al] value [al] modify exact [];
#endif

#if defined(PAGE_DISPLAY) || defined(PAGE_INDEX)
#define START_REGISTER crtc
#else
#define START_REGISTER (12 + (page << 14))
#endif

#if defined(PAGE_DISPLAY) || defined(PAGE_GUARD) || defined(PAGE_INDEX)
#define PAGE_BITS(i, mask) ((long)(permfifo[i].pagesleft & (mask)))
#else
#define PAGE_BITS(i, mask) (permfifo[i].pagesleft & (mask))
#endif

#define FLIP_PAGE() do { \
    outpw(0x3d4, START_REGISTER); \
    page = (page + 1) & 3; \
} while (0)

void nextpage(void)
{
    long i, remaining;
    /* Preserve the two local stack slots in each 10.5 dispatch pass. */
#ifdef PAGE_INDEX
    Byte *src, *dst;
    Byte backend;
#else
    Byte *dst, *src;
#endif
#if defined(PAGE_DISPLAY) || defined(PAGE_INDEX)
    long crtc;
#endif

    switch (in_eax(qsetmode)) {
    case 200:
        if (stereofps) {
            if (ooption0 == 6) {
                stereoblit(stereopage, (Byte *)screen);
                stereopage ^= 1;
                break;
            }
            if (!stereopage) {
                Byte *left = in_ebx((Byte *)screen);
                redblueblit(left + stereopixelwidth, left + 65536, 64000);
            }
            stereopage ^= 1;
            break;
        }

        /* The high bit selects the second sprite pass. The low seven
         * bits count down once after both passes, including a page flip. */
        for (i = permtail; i != permhead; i = NEXT(i)) {
            if (!PAGE_BITS(i, 128)) {
                remaining = permfifo[i].pagesleft & 127;
                if (remaining != numpages && remaining != 0)
                    DRAW(i);
            }
        }

#if defined(PAGE_INDEX)
        backend = in_al(video_backend);
        crtc = 12 + (page << 14);
        switch (backend) {
#elif defined(PAGE_DISPLAY)
        crtc = 12 + (page << 14);
        switch ((unsigned)video_backend) {
#else
        switch (video_backend) {
#endif
        case 0:
            if (chainstat) {
                outpw(0x3d4, 12 + (chainplace & 0xff00));
                chainplace += chainsiz;
                if (chainplace + chainsiz >= 0xb0000)
                    chainplace = 0xa0000;
                if (chainnumpages == 2) {
                    limitrate();
                    faketimerhandler();
                }
            } else {
                outp(plane_port(0x3c4), vga_index(2));
                src = (Byte *)frameplace;
                dst = VGA;
                /* Each call copies a single plane of two scanlines. */
                for (i = 0; i < ydim; i += 2) {
                    outp(plane_port(0x3c5), vga_index(1));
                    chainblit(src, dst, xdim >> 3);
                    outp(plane_port(0x3c5), vga_index(2));
                    chainblit(src + 1, dst, xdim >> 3);
                    outp(plane_port(0x3c5), vga_index(4));
                    chainblit(src + 2, dst, xdim >> 3);
                    outp(plane_port(0x3c5), vga_index(8));
                    chainblit(src + 3, dst, xdim >> 3);
                    src += xdim << 1;
                    dst += xdim >> 1;
                    faketimerhandler();
                }
            }
            break;
        case 1:
            present_regions(page);
            if (!origbuffermode) {
                buffermode = (TRANS_COST > totalarea);
                totalarea = transarea = 0;
            }
            if (++page >= numpages)
                page = 0;
            select_vesa_draw_page(page);
            break;
        case 2:
            copybuf((Byte *)frameplace, VGA, 64000 >> 2);
            break;
#ifndef PAGE_GUARD
        case 3:
            FLIP_PAGE();
            outp(0x3cd, page + (page << 4));
            break;
        case 4:
            FLIP_PAGE();
            outpw(0x3ce, 9 + (page << 12));
            break;
#endif
        case 5:
            FLIP_PAGE();
            outpw(0x3d4, 0x35 + (page << 8));
            break;
#ifdef PAGE_GUARD
        case 3:
        case 4:
            FLIP_PAGE();
            if (video_backend == 3)
                outp(0x3cd, page + (page << 4));
            else
                outpw(0x3ce, 9 + (page << 12));
            break;
#endif
        }

        for (i = permtail; i != permhead; i = NEXT(i)) {
            if (PAGE_BITS(i, 128) && PAGE_BITS(i, 127) >= 2)
                DRAW(i);
        }
        for (i = permtail; i != permhead; i = NEXT(i)) {
            if (PAGE_BITS(i, 127) > 0)
                --permfifo[i].pagesleft;
            if (!PAGE_BITS(i, 127) && i == permtail)
                permtail = NEXT(permtail);
        }
        break;
    case 350:
        outpw(0x3d4, 12 + ((pageoffset >> 11) << 8));
        limitrate();
        pageoffset = 225280 - pageoffset;
        break;
    case 480:
        outpw(0x3d4, 12 + ((pageoffset >> 11) << 8));
        limitrate();
        pageoffset = 399360 - pageoffset;
        break;
    }
    faketimerhandler();
    if (totalclock >= lastageclock + 8 || totalclock < lastageclock) {
        lastageclock = totalclock;
        agecache();
    }
    beforedrawrooms = 1;
    numframes++;
#ifndef FATE_ENGINE_UNIT
    release_page_frame();
    finish_page();
#endif
}

#undef DRAW
#undef NEXT
#undef VGA
