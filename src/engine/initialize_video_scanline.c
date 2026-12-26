// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Select the display hardware and prepare the renderer's page geometry. */
#include "vgaport.h"

extern long qsetmode, stereomode_fate, room_eye, xdim, ydim;
extern long bytesperline, page, display_page_count, numpages_fate, video_page_count;
extern long ylookup[], picking_x, picking_y, half_view_width, view_height;
extern unsigned char video_backend, chainstat, palette[];
extern long current_brightness;
extern long chainplace;
extern char kensmessage[128], engine_signature[128], engine_signature_failure[];
extern char unsupported_chained_mode_message[];

extern void copybuf(const void *, void *, long);
#pragma aux copybuf = "rep movsd" parm [esi] [edi] [ecx] modify exact [ecx esi edi];
#ifndef FATE_RENDER_UNIT
extern unsigned long getkensmessagecrc(long);
#pragma aux getkensmessagecrc = \
    "xor eax,eax" "mov ecx,32" "beg: mov edx,dword ptr [ebx+ecx*4-4]" \
    "ror edx,cl" "adc eax,edx" "bswap eax" "loop short beg" \
    parm [ebx] value [eax] modify exact [eax ebx ecx edx];
#endif
extern void setvmode(long);
#pragma aux setvmode = "int 0x10" parm [eax];
extern void select_vga_register(long, long);
extern long read_crtc(long);
#pragma aux select_vga_register = "out dx,al" parm [edx] [eax] modify exact [];
#pragma aux read_crtc = "in al,dx" parm nomemory [edx] value [eax] modify exact [eax];

extern int printf(const char *, ...);
#pragma aux printf parm caller [] modify exact [eax];
extern void exit(int);
extern void stereoinit(void);
extern long setxmode(long, long);
extern void initialize_vesa_mode(long, long);
extern void setvlinebpl(long);
#pragma aux setvlinebpl parm [eax] modify exact [eax];
extern void setview(long, long, long, long);
/* The clear entry takes the palette index in EAX. */
extern void clearallviews(unsigned long);
extern void setbrightness(long, const unsigned char *);

/* Both exits transfer to the same six-register restore as setviewback.
 * The transfer is a symbolic Watcom branch. The pitch binding emits no
 * instructions and keeps the stride live in ESI through the row loop. */
#ifndef FATE_RENDER_UNIT
extern void finish_restored_view(void);
#pragma aux finish_restored_view aborts modify exact [];
#endif
extern void retain_scanline_pitch(long);
#pragma aux retain_scanline_pitch = "" parm [esi] modify exact [];

void initialize_video_mode(void)
{
    long i;
    unsigned long offset, pitch;

    if (qsetmode == 200)
#ifdef FATE_RENDER_UNIT
        return;
#else
        finish_restored_view();
#endif
    copybuf(engine_signature, kensmessage, 32);
    if (getkensmessagecrc((long)kensmessage) != 0x56c764d4) {
        setvmode(3);
        printf(engine_signature_failure);
        exit(0);
    }

    if (stereomode_fate == 6 || stereomode_fate == 7) {
        setvmode(0x13);
        if (stereomode_fate == 6)
            stereoinit();
        room_eye = 0;
        bytesperline = xdim;
    } else {
        page = 0;
        if (video_backend == 0) {
            setvmode(0x13);
            if (setxmode(xdim, ydim) < 0) {
                setvmode(3);
                printf(unsupported_chained_mode_message, xdim, ydim);
                exit(0);
            }
            chainplace = 0xa0000;
            select_vga_register(0x3c4, 2);
            bytesperline = chainstat ? xdim >> 2 : xdim;
        }
        if ((long)video_backend == 1)
            initialize_vesa_mode(xdim, ydim);
        if ((long)video_backend == 2) {
            xdim = 320;
            ydim = 200;
            setvmode(0x13);
            bytesperline = xdim;
        }
        if ((long)video_backend == 3) {
            xdim = 320;
            ydim = 200;
            setvmode(0x13);
            outp(0x3cd, (page << 4) + page);
            bytesperline = xdim;
        }
        if ((long)video_backend == 4) {
            xdim = 320;
            ydim = 200;
            setvmode(0x13);
            outpw(0x3ce, 0x050f);
            outpw(0x3d4, 0x8529);
            outpw(0x3c4, 0x4806);
            outpw(0x3d4, 0x002f);
            outpw(0x3ce, (page << 12) + 9);
            bytesperline = xdim;
        }
        if ((long)video_backend == 5) {
            xdim = 320;
            ydim = 200;
            setvmode(0x13);
            outpw(0x3d4, 0x4838);
            outpw(0x3d4, 0xa539);
            outp(0x3d4, vga_index(0x31));
            outp(0x3d5, read_crtc(0x3d5) | 9);
            outpw(0x3d4, (page << 8) + 0x35);
            bytesperline = xdim;
        }
    }

    setvlinebpl(bytesperline);
    offset = 0;
    pitch = bytesperline;
    for (i = 0; i <= ydim; ++i) {
        ylookup[i] = offset;
        offset += pitch;
    }
    retain_scanline_pitch(pitch);

    display_page_count = 1;
    if (chainstat)
        display_page_count = numpages_fate;
    if ((long)video_backend == 1)
        display_page_count = video_page_count < 8 ? video_page_count : 8;
    if ((long)video_backend >= 3)
        display_page_count = 4;

    setview(0, 0, xdim - 1, ydim - 1);
    clearallviews(0);
    setbrightness((unsigned char)current_brightness, palette);
    if (picking_x < 0) {
        picking_x = half_view_width;
        picking_y = view_height >> 1;
    }
    qsetmode = 200;
#ifdef FATE_RENDER_UNIT
    return;
#else
    finish_restored_view();
#endif
}
