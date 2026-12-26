/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
/* Mode X timing for the display sizes offered by the video menu. */
#include "vgaport.h"

extern long xdim, ydim;

/* Unlike inp(), the original byte read leaves the high bytes alone. */
extern long read_crtc(long port);
#pragma aux read_crtc = "in al,dx" parm nomemory [edx] value [eax] modify exact [eax]

#define CRTC 0x3d4
#define SEQ 0x3c4
#define MISC_READ 0x3cc
#define MISC_WRITE 0x3c2
#define SET_CLOCK(mask, bits) do { \
    outpw(SEQ, 0x100); \
    outp(MISC_WRITE, (read_crtc(MISC_READ) & (mask)) | (bits)); \
    outpw(SEQ, 0x300); \
} while (0)
#define VERTICAL(sync, total, overflow, scan, start, end, display, blank, resume) do { \
    SET_CLOCK(0x3f, sync); \
    outpw(CRTC, ((total) << 8) | 6); \
    outpw(CRTC, ((overflow) << 8) | 7); \
    outpw(CRTC, ((scan) << 8) | 9); \
    outpw(CRTC, ((start) << 8) | 0x10); \
    outpw(CRTC, ((end) << 8) | 0x11); \
    outpw(CRTC, ((display) << 8) | 0x12); \
    outpw(CRTC, ((blank) << 8) | 0x15); \
    outpw(CRTC, ((resume) << 8) | 0x16); \
} while (0)

/* initialize_video_mode passes width and height in EAX and EDX. The
 * routine itself reads the global dimensions again after port writes. */
long setxmode(long width, long height)
{
    long repeat;

    /* Unlock CRTC writes and disable chained addressing. */
    outp(CRTC, vga_index(0x11));
    outp(CRTC + 1, read_crtc(CRTC + 1) & 0x7f);
    outpw(CRTC, 0x14);
    outpw(CRTC, 0xe317);
    outpw(SEQ, 0x604);
    switch (xdim) {
    case 256:
        SET_CLOCK(0xf3, 0);
        outpw(CRTC, 0x5f00);
        outpw(CRTC, 0x8203);
        outpw(CRTC, 0x4e04);
        outpw(CRTC, 0x9605);
        break;
    case 320:
        SET_CLOCK(0xf3, 0);
        outpw(CRTC, 0x5f00);
        outpw(CRTC, 0x8203);
        outpw(CRTC, 0x5404);
        outpw(CRTC, 0x8005);
        break;
    case 360:
        SET_CLOCK(0xf3, 4);
        outpw(CRTC, 0x6b00);
        outpw(CRTC, 0x8e03);
        outpw(CRTC, 0x5e04);
        outpw(CRTC, 0x8a05);
        break;
    case 400:
        SET_CLOCK(0xf3, 4);
        outpw(CRTC, 0x7400);
        outpw(CRTC, 0x9203);
        outpw(CRTC, 0x6504);
        outpw(CRTC, 0x6c04);
        outpw(CRTC, 0x8105);
        break;
    default:
        return -1;
    }
    outpw(CRTC, 1 + (((xdim >> 2) - 1) << 8));
    outpw(CRTC, 2 + ((xdim >> 2) << 8));
    outpw(CRTC, 0x13 + ((xdim >> 3) << 8));

    switch (ydim) {
    case 300:
        VERTICAL(0x80, 0x46, 0x1f, 0x40, 0x31, 0x80, 0x2b, 0x2f, 0x44);
        break;
    case 350:
        VERTICAL(0x80, 0x7c, 0x1f, 0x40, 0x62, 0x80, 0x5d, 0x5d, 0x7a);
        break;
    case 360:
        VERTICAL(0x40, 0xbf, 0x1f, 0x40, 0x88, 0x85, 0x67, 0x6d, 0xba);
        break;
    case 200: case 400:
        VERTICAL(0x40, 0xbf, 0x1f, 0x40, 0x9c, 0x8e, 0x8f, 0x96, 0xb9);
        break;
    case 240: case 480:
        VERTICAL(0xc0, 0x0d, 0x3e, 0x40, 0xea, 0xac, 0xdf, 0xe7, 0x06);
        break;
    case 256: case 512:
        VERTICAL(0xc0, 0x23, 0xb2, 0x60, 0x0a, 0xac, 0xff, 0x07, 0x1a);
        break;
    case 270: case 540:
        VERTICAL(0xc0, 0x30, 0xf0, 0x60, 0x20, 0xa9, 0x1b, 0x1f, 0x2f);
        break;
    }
    /* The caller must select a supported height. On any other height
     * the original leaves the repeat count undefined in EBX. */
    switch (ydim) {
    case 200: case 240: case 256: case 270:
        repeat = 1;
        break;
    case 300: case 350: case 360: case 400: case 480: case 512: case 540:
        repeat = 0;
        break;
    }
    outp(CRTC, vga_index(9));
    outp(CRTC + 1, (read_crtc(CRTC + 1) & 0xe0) | (repeat & 31));
    return 0;
}
