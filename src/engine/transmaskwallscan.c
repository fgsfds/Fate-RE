// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

extern short globalpicnum, globalshiftval;
extern short tilesizx[], tilesizy[], startumost[], startdmost[];
#ifndef FATE_ENGINE_UNIT
extern unsigned char walock[], gotpic[], pow2char[], chainstat;
extern unsigned char *waloff[];
extern long windowx1, viewoffset;

extern void loadtile(long tile);
#pragma aux loadtile parm [eax] modify exact [eax];
#else
extern unsigned char walock[];
extern char gotpic[], pow2char[], chainstat;
extern long waloff[], windowx1, viewoffset;
extern void loadtile(short);
#endif
extern void setuptvlineasm(long shift);
#pragma aux setuptvlineasm parm [eax] modify exact [eax];
#ifdef FATE_ENGINE_UNIT
extern void transmaskvline(long), transmaskvline2(long), faketimerhandler(void);
#else
extern void transmaskvline(long column);
#pragma aux transmaskvline parm [eax] modify exact [eax];
extern void transmaskvline2(long column);
#pragma aux transmaskvline2 parm [eax] modify exact [eax];
extern void faketimerhandler(void);
#pragma aux faketimerhandler modify exact [eax];
extern void ceiling_sprite_restore_registers(void);
#pragma aux ceiling_sprite_restore_registers aborts modify exact [];

/* The shared tail restores registers after we release the two columns. */
extern void release_columns(void);
#pragma aux release_columns = "add esp,8" modify exact [];
#endif

/* The cache update uses only the low bytes of two index registers. */
extern void warm_translucent_tile(void);
#pragma aux warm_translucent_tile = "mov byte ptr [eax + walock], 199" modify exact [];
extern unsigned char bits_low_byte(void);
#pragma aux bits_low_byte = value [dl] modify exact [];
extern void in_bits_low_byte(unsigned char value);
#pragma aux in_bits_low_byte = "" parm [dl] modify exact [];
extern unsigned char tile_mask_low_byte(void);
#pragma aux tile_mask_low_byte = value [bl] modify exact [];
extern void in_tile_mask_low_byte(unsigned char value);
#pragma aux in_tile_mask_low_byte = "" parm [bl] modify exact [];
extern long from_ax(void);
#pragma aux from_ax = value [eax] modify exact [];
extern void in_ax(long value);
#pragma aux in_ax = "" parm [eax] modify exact [];

extern long from_bx(void);
#pragma aux from_bx = value [ebx] modify exact [];
extern void in_bx(long value);
#pragma aux in_bx = "" parm [ebx] modify exact [];

extern short tile_number(short);
#pragma aux tile_number = "" parm [ax] value [ax] modify exact [eax ebx ecx edx];
extern void trans_out(long, long);
#pragma aux trans_out = "out dx, al" parm [edx] [eax] modify exact [];
extern void koutpw(long, long);
#pragma aux koutpw = "out dx, ax" parm [edx] [eax] modify exact [];
extern unsigned char view_low(unsigned char);
#pragma aux view_low = "" parm [dl] value [dl] modify exact [edx];

/* Dispatch translucent wall columns in pairs, with single edge columns. */
void transmaskwallscan(long left, long right)
{
    unsigned char stop_plane, plane;
    long x, start;

    in_ax(tile_number(globalpicnum));
    in_bx(from_ax());
    if (walock[from_ax()] < (unsigned char)200)
        warm_translucent_tile();
    in_ax((unsigned long)from_ax() >> 3);
    in_bx(from_bx() & 7);
    in_bits_low_byte(gotpic[from_ax()]);
    in_tile_mask_low_byte(pow2char[from_bx()]);
    in_bits_low_byte(bits_low_byte() | tile_mask_low_byte());
    gotpic[from_ax()] = bits_low_byte();

    if (tilesizx[globalpicnum] <= 0 || tilesizy[globalpicnum] <= 0)
        goto done;
    if (!waloff[globalpicnum])
        loadtile(globalpicnum);
    setuptvlineasm(globalshiftval);

    if (chainstat) {
        unsigned char offset = view_low((unsigned char)viewoffset);
        plane = (left + offset) & 3;
        stop_plane = plane;
        if (right - left < 4)
            stop_plane = (right + 1 + offset) & 3;
        start = left;
        do {
            trans_out(0x3c5, pow2char[plane]);
            koutpw(0x3ce, 4 + (((short)plane & 3) << 8));
            x = start;
            while (startumost[x + windowx1] > startdmost[x + windowx1] && x <= right)
                x += 4;
            if (x <= right && (x & 1)) {
                transmaskvline(x);
                x += 4;
            }
            while (x <= right - 4) {
                transmaskvline2(x);
                x += 8;
            }
            while (x <= right) {
                transmaskvline(x);
                x += 4;
            }
            plane = (plane + 1) & 3;
            start++;
        } while (plane != stop_plane);
    } else {
        x = left;
        while (startumost[x + windowx1] > startdmost[x + windowx1] && x <= right)
            x++;
        if (x <= right && (x & 1)) {
            transmaskvline(x);
            x++;
        }
        while (x < right) {
            transmaskvline2(x);
            x += 2;
        }
        while (x <= right) {
            transmaskvline(x);
            x++;
        }
    }
    faketimerhandler();
done:
#ifdef FATE_ENGINE_UNIT
    return;
#else
    release_columns();
    ceiling_sprite_restore_registers();
#endif
}
