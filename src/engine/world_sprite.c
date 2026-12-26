// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Face, wall and floor sprites. See docs/BUILD-SOURCE-REFERENCES.md for sources and ABI. */
#include "bgeom.h"
#include "bsprite.h"

/* Pass 0 is the complete historical function. The bundled compiler
 * emits the same algorithm with different promotions, register loads
 * and product orders. Passes 1-3 supply the main runs. Passes 4-11
 * supply only whole branches with the original displacements. */
#ifndef SPRITE_PASS
#define SPRITE_PASS 0
#endif
#if SPRITE_PASS == 1
#define drawsprite render_world_sprite
#elif SPRITE_PASS == 2
#define drawsprite render_sprite_projection
#elif SPRITE_PASS == 3
#define drawsprite render_sprite_occlusion
#elif SPRITE_PASS == 4
#define drawsprite check_sprite_dimensions
#elif SPRITE_PASS == 5
#define drawsprite select_face_sprite
#elif SPRITE_PASS == 6
#define drawsprite check_face_span
#elif SPRITE_PASS == 7
#define drawsprite finish_face_sprite
#elif SPRITE_PASS == 8
#define drawsprite compare_wall_depth
#elif SPRITE_PASS == 9
#define drawsprite clip_wall_sprite
#elif SPRITE_PASS == 10
#define drawsprite test_sprite_side
#elif SPRITE_PASS == 11
#define drawsprite clip_floor_sprite
#elif SPRITE_PASS != 0
#error Unknown sprite pass
#endif

#define MAXTILES 4096
#define MAXWALLSB 2048
#define min(a,b) (((a) < (b)) ? (a) : (b))
#define max(a,b) (((a) > (b)) ? (a) : (b))

typedef char sector_size[sizeof(sectortype) == 40 ? 1 : -1];
typedef char wall_size[sizeof(walltype) == 32 ? 1 : -1];
typedef char sprite_size[sizeof(spritetype) == 44 ? 1 : -1];

extern sectortype sector[];
extern walltype wall[];
extern spritetype tsprite[];

extern long spritesx[], spritesy[], picanm[], waloff[], pow2long[];
extern short tilesizx[], tilesizy[], sintable[], thewall[], startumost[], startdmost[];
extern char automapping, show2dsprite[], gotpic[], pow2char[];
extern unsigned char walock[], picsiz[];

extern long rx1[], ry1[], rx2[], ry2[], xb1[], xb2[], scan_left_depth[], scan_right_depth[];
extern long rxi[], ryi[], rzi[], rxi2[], ryi2[], rzi2[], xsi[], ysi[];
extern short uwall[], dwall[], smost[], smoststart[];
extern long lwall[], swall[], smostwall[], smostwallcnt;
extern char smostwalltype[];

extern short searchit, searchsector, searchstat, searchwall;
extern long picking_x, searchy;
#if SPRITE_PASS == 2 || SPRITE_PASS == 6 || SPRITE_PASS == 11
extern volatile long halfxdimen;
#else
extern long halfxdimen;
#endif
extern long windowx1, windowy1, xdimen, ydimen, xdimscale, xdimenscale;
extern long xyaspect, yxaspect, reciptable[];
extern volatile unsigned long fpuasm;
extern short globalang, globalpicnum;
extern long globalposx, globalposy, globalposz, globalhoriz;
extern long globalpal, cosglobalang, singlobalang, globalshade;
extern long globalvisibility, globalhisibility, globvis;
extern long globalorientation, globalbufplc;
#if SPRITE_PASS >= 2
/* Keep the raster setup stores and reloads visible to the compiler. */
extern volatile long globalx1, globaly1, globalx2, globaly2;
extern volatile short globalshiftval;
#else
extern long globalx1, globaly1, globalx2, globaly2;
extern short globalshiftval;
#endif

/* The original fields are bytes and shorts. Promote each family of
 * comparisons independently, keeping the same signed or unsigned value. */
#if SPRITE_PASS == 2 || SPRITE_PASS == 3 || SPRITE_PASS >= 6
#define sector_flags(v) ((long)(v))
#else
#define sector_flags(v) (v)
#endif
#if SPRITE_PASS == 7 || SPRITE_PASS == 9
#define repeat_value(v) (v)
#else
#define repeat_value(v) sector_flags(v)
#endif
#if SPRITE_PASS == 8 || SPRITE_PASS == 10
#define picking_mode searchit
#else
#define picking_mode sector_flags(searchit)
#endif

#if SPRITE_PASS == 2 || SPRITE_PASS == 3
#define min_depth(j) min(scan_right_depth[j],scan_left_depth[j])
#define max_depth(j) max(scan_right_depth[j],scan_left_depth[j])
#else
#define min_depth(j) min(scan_left_depth[j],scan_right_depth[j])
#define max_depth(j) max(scan_left_depth[j],scan_right_depth[j])
#endif
#if SPRITE_PASS == 3 || SPRITE_PASS == 6 || SPRITE_PASS >= 8
#define clip_type(i) ((long)smostwalltype[i])
#else
#define clip_type(i) smostwalltype[i]
#endif
extern long globalxpanning, globalypanning, globalyscale, globalzd;

extern void maskwallscan(long, long, short *, short *, long *, long *);
extern void transmaskwallscan(long, long);
extern long spritewallfront(spritetype *, long);
extern long owallmost(short *, long, long);
extern long animateoffs(long, long);
extern void loadtile(short);
extern void ceilspritescan(long, long);
extern void settransnormal(void);
#pragma aux settransnormal parm;
extern void settransreverse(void);
#pragma aux settransreverse parm;
extern void msethlineshift(long, long);
#pragma aux msethlineshift parm [eax] [ebx];
extern void tsethlineshift(long, long);
#pragma aux tsethlineshift parm [eax] [ebx];

extern void clearbuf(long, long, long);
#pragma aux clearbuf = \
    "rep stosd" \
    parm [edi][ecx][eax] \
    modify exact [edi ecx];

extern void clearbufbyte(long, long, long);
#pragma aux clearbufbyte = \
    "cmp ecx, 4" \
    "jae longcopy" \
    "test cl, 1" \
    "jz preskip" \
    "stosb" \
    "preskip: shr ecx, 1" \
    "rep stosw" \
    "jmp endit" \
    "longcopy: test edi, 1" \
    "jz skip1" \
    "stosb" \
    "dec ecx" \
    "skip1: test edi, 2" \
    "jz skip2" \
    "stosw" \
    "sub ecx, 2" \
    "skip2: mov ebx, ecx" \
    "shr ecx, 2" \
    "rep stosd" \
    "test bl, 2" \
    "jz skip3" \
    "stosw" \
    "skip3: test bl, 1" \
    "jz endit" \
    "stosb" \
    "endit:" \
    parm [edi][ecx][eax] \
    modify [ebx];

/* This unit passes the sprite's byte-sized repeat count to both
 * divscale and mulscale15. setgotpic similarly receives a word. */
extern long divscale(long, unsigned char, long);
#pragma aux divscale = \
    "mov edx, eax" \
    "shl eax, cl" \
    "neg cl" \
    "sar edx, cl" \
    "idiv ebx" \
    parm nomemory [eax][ebx][ecx] \
    modify exact [eax ecx edx];

extern long divscale16(long, long);
#pragma aux divscale16 = \
    "mov edx, eax" \
    "sar edx, 16" \
    "shl eax, 16" \
    "idiv ebx" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long divscale18(long, long);
#pragma aux divscale18 = \
    "mov edx, eax" \
    "sar edx, 14" \
    "shl eax, 18" \
    "idiv ebx" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long divscale19(long, long);
#pragma aux divscale19 = \
    "mov edx, eax" \
    "sar edx, 13" \
    "shl eax, 19" \
    "idiv ebx" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long divscale24(long, long);
#pragma aux divscale24 = \
    "mov edx, eax" \
    "sar edx, 8" \
    "shl eax, 24" \
    "idiv ebx" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long divscale30(long, long);
#pragma aux divscale30 = \
    "mov edx, eax" \
    "sar edx, 2" \
    "shl eax, 30" \
    "idiv ebx" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long divscale32(long, long);
#pragma aux divscale32 = \
    "xor eax, eax" \
    "idiv ebx" \
    parm nomemory [edx][ebx] \
    modify exact [eax edx];

extern long dmulscale10(long, long, long, long);
#pragma aux dmulscale10 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 10" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

extern long dmulscale12(long, long, long, long);
#pragma aux dmulscale12 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 12" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

extern long dmulscale14(long, long, long, long);
#pragma aux dmulscale14 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 14" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

extern long dmulscale32(long, long, long, long);
#pragma aux dmulscale32 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi] \
    value [edx];

extern long dmulscale6(long, long, long, long);
#pragma aux dmulscale6 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 6" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

extern long dmulscale8(long, long, long, long);
#pragma aux dmulscale8 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 8" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

extern long klabs(long);
#pragma aux klabs = \
    "test eax, eax" \
    "jns skipnegate" \
    "neg eax" \
    "skipnegate:" \
    parm nomemory [eax];

extern long krecipasm(long);
#pragma aux krecipasm = \
    "mov fpuasm, eax" \
    "fild dword ptr fpuasm" \
    "add eax, eax" \
    "fstp dword ptr fpuasm" \
    "sbb ebx, ebx" \
    "mov eax, fpuasm" \
    "mov ecx, eax" \
    "and eax, 0x007ff000" \
    "shr eax, 10" \
    "sub ecx, 0x3f800000" \
    "shr ecx, 23" \
    "mov eax, dword ptr reciptable[eax]" \
    "sar eax, cl" \
    "xor eax, ebx" \
    parm [eax] \
    modify exact [eax ebx ecx];

extern long mulscale(long, long, long);
#pragma aux mulscale = \
    "imul ebx" \
    "shrd eax, edx, cl" \
    parm nomemory [eax][ebx][ecx] \
    modify exact [eax edx];

extern long mulscale10(long, long);
#pragma aux mulscale10 = \
    "imul ebx" \
    "shrd eax, edx, 10" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale11(long, long);
#pragma aux mulscale11 = \
    "imul ebx" \
    "shrd eax, edx, 11" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale12(long, long);
#pragma aux mulscale12 = \
    "imul ebx" \
    "shrd eax, edx, 12" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale14(long, long);
#pragma aux mulscale14 = \
    "imul ebx" \
    "shrd eax, edx, 14" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale15(long, unsigned char);
#pragma aux mulscale15 = \
    "imul ebx" \
    "shrd eax, edx, 15" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale16(long, long);
#pragma aux mulscale16 = \
    "imul ebx" \
    "shrd eax, edx, 16" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale19(long, long);
#pragma aux mulscale19 = \
    "imul ebx" \
    "shrd eax, edx, 19" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale2(long, long);
#pragma aux mulscale2 = \
    "imul ebx" \
    "shrd eax, edx, 2" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale20(long, long);
#pragma aux mulscale20 = \
    "imul ebx" \
    "shrd eax, edx, 20" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale24(long, long);
#pragma aux mulscale24 = \
    "imul ebx" \
    "shrd eax, edx, 24" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale30(long, long);
#pragma aux mulscale30 = \
    "imul ebx" \
    "shrd eax, edx, 30" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale31(long, long);
#pragma aux mulscale31 = \
    "imul ebx" \
    "shrd eax, edx, 31" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale4(long, long);
#pragma aux mulscale4 = \
    "imul ebx" \
    "shrd eax, edx, 4" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale8(long, long);
#pragma aux mulscale8 = \
    "imul ebx" \
    "shrd eax, edx, 8" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale9(long, long);
#pragma aux mulscale9 = \
    "imul ebx" \
    "shrd eax, edx, 9" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern void qinterpolatedown16(long, long, long, long);
#pragma aux qinterpolatedown16 = \
    "mov ebx, ecx" \
    "shr ecx, 1" \
    "jz skipbegcalc" \
    "begqcalc: lea edi, [edx+esi]" \
    "sar edx, 16" \
    "mov dword ptr [eax], edx" \
    "lea edx, [edi+esi]" \
    "sar edi, 16" \
    "mov dword ptr [eax+4], edi" \
    "add eax, 8" \
    "dec ecx" \
    "jnz begqcalc" \
    "test ebx, 1" \
    "jz skipbegqcalc2" \
    "skipbegcalc: sar edx, 16" \
    "mov dword ptr [eax], edx" \
    "skipbegqcalc2:" \
    parm [eax][ecx][edx][esi] \
    modify exact [eax ebx ecx edx edi];

extern void qinterpolatedown16short(long, long, long, long);
#pragma aux qinterpolatedown16short = \
    "test ecx, ecx" \
    "jz endit" \
    "test al, 2" \
    "jz skipalignit" \
    "mov ebx, edx" \
    "sar ebx, 16" \
    "mov word ptr [eax], bx" \
    "add edx, esi" \
    "add eax, 2" \
    "dec ecx" \
    "jz endit" \
    "skipalignit: sub ecx, 2" \
    "jc finishit" \
    "begqcalc: mov ebx, edx" \
    "add edx, esi" \
    "sar ebx, 16" \
    "mov edi, edx" \
    "and edi, 0ffff0000h" \
    "add edx, esi" \
    "add ebx, edi" \
    "mov dword ptr [eax], ebx" \
    "add eax, 4" \
    "sub ecx, 2" \
    "jnc begqcalc" \
    "test cl, 1" \
    "jz endit" \
    "finishit: mov ebx, edx" \
    "sar ebx, 16" \
    "mov word ptr [eax], bx" \
    "endit:" \
    parm [eax][ecx][edx][esi] \
    modify exact [eax ebx ecx edx edi];

extern long scale(long, long, long);
#pragma aux scale = \
    "imul ebx" \
    "idiv ecx" \
    parm nomemory [eax][ebx][ecx] \
    modify exact [eax edx];

extern void setgotpic(short);
#pragma aux setgotpic = \
    "mov ebx, eax" \
    "cmp byte ptr walock[eax], 200" \
    "jae skipit" \
    "mov byte ptr walock[eax], 199" \
    "skipit: shr eax, 3" \
    "and ebx, 7" \
    "mov dl, byte ptr gotpic[eax]" \
    "mov bl, byte ptr pow2char[ebx]" \
    "or dl, bl" \
    "mov byte ptr gotpic[eax], dl" \
    parm [eax] \
    modify exact [eax ebx ecx edx];

#ifndef FATE_ENGINE_UNIT
/* The engine shares its six-register return sequence with the masked
 * column renderer. Expose that jump to the linker as a named call. */
extern void finish_drawsprite(void);
#pragma aux finish_drawsprite aborts modify exact [];
extern void release_sprite_frame(void);
/* These three complete controls spill two more longs. No private
 * epilogue from them is placed in the executable. */
#if SPRITE_PASS == 4 || SPRITE_PASS == 7 || SPRITE_PASS == 9
#pragma aux release_sprite_frame = "add esp,208" modify exact [];
#else
#pragma aux release_sprite_frame = "add esp,200" modify exact [];
#endif
#endif

void drawsprite(long snum)
{
    spritetype *tspr;
    sectortype *sec;
    long startum, startdm, sectnum, xb, yp, cstat;
    long siz, xsiz, ysiz, xoff, yoff, xspan, yspan;
    long x1, y1, x2, y2, lx, rx, dalx2, darx2, i, j, k, x, linum, linuminc;
    long yinc, z, z1, z2, xp1, yp1, xp2, yp2;
    long xv, yv, top, topinc, bot, botinc, hplc, hinc;
    long cosang, sinang, dax, day, lpoint, lmax, rpoint, rmax, dax1, dax2, y;
    long npoints, npoints2, zz, t, zsgn, zzsgn;
    short tilenum, spritenum;
    char swapped;

    tspr = &tsprite[snum];

    xb = spritesx[snum];
    yp = spritesy[snum];
    tilenum = tspr->picnum;
    spritenum = tspr->owner;
    if (picanm[tilenum]&192) tilenum += animateoffs(tilenum,spritenum+32768);
    if ((tilesizx[tilenum] <= 0) || (tilesizy[tilenum] <= 0) || (spritenum < 0))
        goto done;
    if ((repeat_value(tspr->xrepeat) <= 0) || (repeat_value(tspr->yrepeat) <= 0)) goto done;

    sectnum = tspr->sectnum; sec = &sector[sectnum];
    cstat = tspr->cstat;
    globalpal = tspr->pal;
    globalshade = tspr->shade;

    if (cstat&2)
    {
        if (cstat&512) settransreverse(); else settransnormal();
    }

    xoff = (long)((signed char)((picanm[tilenum]>>8)&255))+((long)tspr->xoffset);
    yoff = (long)((signed char)((picanm[tilenum]>>16)&255))+((long)tspr->yoffset);

    /* Only the two camera-facing modes mark sprites on the automap. */
    if (((cstat&48) == 0) || ((cstat&48) == 48))
    {
        if (yp <= (4<<8)) goto done;

        siz = divscale19(xdimenscale,yp);

        xv = mulscale16(((long)tspr->xrepeat)<<16,xyaspect);

        xspan = tilesizx[tilenum];
        yspan = tilesizy[tilenum];
        xsiz = mulscale30(siz,xv*xspan);
        ysiz = mulscale14(siz,tspr->yrepeat*yspan);

        if (((tilesizx[tilenum]>>11) >= xsiz) || (yspan >= (ysiz>>1)))
            goto done;  // Watch out for divscale overflow

        x1 = xb-(xsiz>>1);
        if (xspan&1) x1 += mulscale31(siz,xv);  // Odd xspans
        i = mulscale30(siz,xv*xoff);
        if ((cstat&4) == 0) x1 -= i; else x1 += i;

        y1 = mulscale16(tspr->z-globalposz,siz);
        y1 -= mulscale14(siz,tspr->yrepeat*yoff);
        y1 += (globalhoriz<<8)-ysiz;
        if (cstat&128)
        {
            y1 += (ysiz>>1);
            if (yspan&1) y1 += mulscale15(siz,tspr->yrepeat);  // Odd yspans
        }

        x2 = x1+xsiz-1;
        y2 = y1+ysiz-1;
        if ((y1|255) >= (y2|255)) goto done;

        lx = (x1>>8)+1; if (lx < 0) lx = 0;
        rx = (x2>>8); if (rx >= xdimen) rx = xdimen-1;
        if (lx > rx) goto done;

        yinc = divscale32(yspan,ysiz);

        if ((sector_flags(sec->ceilingstat)&3) == 0)
            startum = globalhoriz+mulscale24(siz,sec->ceilingz-globalposz)-1;
        else
            startum = 0;
        if ((sector_flags(sec->floorstat)&3) == 0)
            startdm = globalhoriz+mulscale24(siz,sec->floorz-globalposz)+1;
        else
            startdm = 0x7fffffff;
        if ((y1>>8) > startum) startum = (y1>>8);
        if ((y2>>8) < startdm) startdm = (y2>>8);

        if (startum < -32768) startum = -32768;
        if (startdm > 32767) startdm = 32767;
        if (startum >= startdm) goto done;

        if ((cstat&4) == 0)
        {
            linuminc = divscale24(xspan,xsiz);
            linum = mulscale8((lx<<8)-x1,linuminc);
        }
        else
        {
            linuminc = -divscale24(xspan,xsiz);
            linum = mulscale8((lx<<8)-x2,linuminc);
        }
        if ((cstat&8) > 0)
        {
            yinc = -yinc;
            i = y1; y1 = y2; y2 = i;
        }

        for(x=lx;x<=rx;x++)
        {
#if SPRITE_PASS == 5
            uwall[x] = max((short)startum,startumost[x+windowx1]-windowy1);
            dwall[x] = min((short)startdm,startdmost[x+windowx1]-windowy1);
#else
            uwall[x] = max(startumost[x+windowx1]-windowy1,(short)startum);
            dwall[x] = min(startdmost[x+windowx1]-windowy1,(short)startdm);
#endif
        }
        for(i=smostwallcnt-1;i>=0;i--)
        {
            j = smostwall[i];
            if ((xb1[j] > rx) || (xb2[j] < lx)) continue;
            if ((yp <= scan_left_depth[j]) && (yp <= scan_right_depth[j])) continue;
            if (spritewallfront(tspr,(long)thewall[j]) &&
                ((yp <= scan_left_depth[j]) || (yp <= scan_right_depth[j]))) continue;

            dalx2 = max(xb1[j],lx); darx2 = min(xb2[j],rx);

            switch(clip_type(i))
            {
                case 0:
                    if (dalx2 <= darx2)
                    {
                        if ((dalx2 == lx) && (darx2 == rx)) goto done;
                        clearbufbyte((long)&dwall[dalx2],(darx2-dalx2+1)*sizeof(dwall[0]),0L);
                    }
                    break;
                case 1:
                    k = smoststart[i] - xb1[j];
                    for(x=dalx2;x<=darx2;x++)
                        if (smost[k+x] > uwall[x]) uwall[x] = smost[k+x];
                    break;
                case 2:
                    k = smoststart[i] - xb1[j];
                    for(x=dalx2;x<=darx2;x++)
                        if (smost[k+x] < dwall[x]) dwall[x] = smost[k+x];
                    break;
            }
        }

        if (uwall[rx] >= dwall[rx])
        {
            for(x=lx;x<rx;x++)
                if (uwall[x] < dwall[x]) break;
            if (x == rx) goto done;
        }

        if ((picking_mode >= 1) && (picking_x >= lx) && (picking_x <= rx))
            if ((searchy >= uwall[picking_x]) && (searchy < dwall[picking_x]))
            {
                searchsector = sectnum; searchwall = spritenum;
                searchstat = 3; searchit = 1;
            }

        z2 = tspr->z - ((yoff*tspr->yrepeat)<<2);
        if (cstat&128)
        {
            z2 += ((yspan*tspr->yrepeat)<<1);
            if (yspan&1) z2 += (tspr->yrepeat<<1);        // Odd yspans
        }
        z1 = z2 - ((yspan*tspr->yrepeat)<<2);

        globalorientation = 0;
        globalpicnum = tilenum;
        if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
        globalxpanning = 0L;
        globalypanning = 0L;
        globvis = globalvisibility;
        if (sec->visibility != 0)
            globvis = mulscale4(globvis,(long)((unsigned char)(sec->visibility+16)));
        globalshiftval = (picsiz[globalpicnum]>>4);
        if (pow2long[globalshiftval] != tilesizy[globalpicnum]) globalshiftval++;
        globalshiftval = 32-globalshiftval;
        globalyscale = divscale(512,tspr->yrepeat,globalshiftval-19);
        globalzd = (((globalposz-z1)*globalyscale)<<8);
        if ((cstat&8) > 0)
        {
            globalyscale = -globalyscale;
            globalzd = (((globalposz-z2)*globalyscale)<<8);
        }

        qinterpolatedown16((long)&lwall[lx],rx-lx+1,linum,linuminc);
#if SPRITE_PASS == 6
        clearbuf((long)&swall[lx],rx-lx+1,mulscale19(xdimscale,yp));
#else
        clearbuf((long)&swall[lx],rx-lx+1,mulscale19(yp,xdimscale));
#endif

        if ((cstat&2) == 0)
            maskwallscan(lx,rx,uwall,dwall,swall,lwall);
        else
            transmaskwallscan(lx,rx);

#if SPRITE_PASS && SPRITE_PASS != 5
        if ((long)automapping == 1)
#else
        if (automapping == 1)
#endif
            show2dsprite[spritenum>>3] |= pow2char[spritenum&7];
    }
    else if ((cstat&48) == 16)
    {
        /* Project a wall-aligned sprite into the last wall buffer slot. */
        if ((cstat&4) > 0) xoff = -xoff;
        if ((cstat&8) > 0) yoff = -yoff;

        xspan = tilesizx[tilenum]; yspan = tilesizy[tilenum];
        xv = tspr->xrepeat*sintable[(tspr->ang+2560+1536)&2047];
        yv = tspr->xrepeat*sintable[(tspr->ang+2048+1536)&2047];
        i = (xspan>>1)+xoff;
        x1 = tspr->x-globalposx-mulscale16(xv,i); x2 = x1+mulscale16(xv,xspan);
        y1 = tspr->y-globalposy-mulscale16(yv,i); y2 = y1+mulscale16(yv,xspan);

        yp1 = dmulscale6(x1,cosglobalang,y1,singlobalang);
        yp2 = dmulscale6(x2,cosglobalang,y2,singlobalang);
        if ((yp1 <= 0) && (yp2 <= 0)) goto done;
        xp1 = dmulscale6(y1,cosglobalang,-x1,singlobalang);
        xp2 = dmulscale6(y2,cosglobalang,-x2,singlobalang);

        x1 += globalposx; y1 += globalposy;
        x2 += globalposx; y2 += globalposy;

        swapped = 0;
        if (dmulscale32(xp1,yp2,-xp2,yp1) >= 0)  // Back-facing wall sprite
        {
            if ((cstat&64) != 0) goto done;
            i = xp1, xp1 = xp2, xp2 = i;
            i = yp1, yp1 = yp2, yp2 = i;
            i = x1, x1 = x2, x2 = i;
            i = y1, y1 = y2, y2 = i;
            swapped = 1;
        }

        if (xp1 >= -yp1)
        {
            if (xp1 > yp1) goto done;

            if (yp1 == 0) goto done;
            xb1[MAXWALLSB-1] = halfxdimen + scale(xp1,halfxdimen,yp1);
            if (xp1 >= 0) xb1[MAXWALLSB-1]++;   // Correct for signed division
            if (xb1[MAXWALLSB-1] >= xdimen) xb1[MAXWALLSB-1] = xdimen-1;
            scan_left_depth[MAXWALLSB-1] = yp1;
        }
        else
        {
            if (xp2 < -yp2) goto done;
            xb1[MAXWALLSB-1] = 0;
            i = yp1-yp2+xp1-xp2;
            if (i == 0) goto done;
            scan_left_depth[MAXWALLSB-1] = yp1 + scale(yp2-yp1,xp1+yp1,i);
        }
        if (xp2 <= yp2)
        {
            if (xp2 < -yp2) goto done;

            if (yp2 == 0) goto done;
            xb2[MAXWALLSB-1] = halfxdimen + scale(xp2,halfxdimen,yp2) - 1;
            if (xp2 >= 0) xb2[MAXWALLSB-1]++;   // Correct for signed division
            if (xb2[MAXWALLSB-1] >= xdimen) xb2[MAXWALLSB-1] = xdimen-1;
            scan_right_depth[MAXWALLSB-1] = yp2;
        }
        else
        {
            if (xp1 > yp1) goto done;

            xb2[MAXWALLSB-1] = xdimen-1;
            i = xp2-xp1+yp1-yp2;
            if (i == 0) goto done;
            scan_right_depth[MAXWALLSB-1] = yp1 + scale(yp2-yp1,yp1-xp1,i);
        }

        if ((scan_left_depth[MAXWALLSB-1] < 256) || (scan_right_depth[MAXWALLSB-1] < 256) ||
            (xb1[MAXWALLSB-1] > xb2[MAXWALLSB-1]))
            goto done;

        topinc = -mulscale10(yp1,xspan);
        top = (((mulscale10(xp1,xdimen) - mulscale9(xb1[MAXWALLSB-1]-halfxdimen,yp1))*xspan)>>3);
        botinc = ((yp2-yp1)>>8);
        bot = mulscale11(xp1-xp2,xdimen) + mulscale2(xb1[MAXWALLSB-1]-halfxdimen,botinc);

        j = xb2[MAXWALLSB-1]+3;
        z = mulscale20(top,krecipasm(bot));
        lwall[xb1[MAXWALLSB-1]] = (z>>8);
        for(x=xb1[MAXWALLSB-1]+4;x<=j;x+=4)
        {
            top += topinc; bot += botinc;
            zz = z; z = mulscale20(top,krecipasm(bot));
            lwall[x] = (z>>8);
            i = ((z+zz)>>1);
            lwall[x-2] = (i>>8);
            lwall[x-3] = ((i+zz)>>9);
            lwall[x-1] = ((i+z)>>9);
        }

        if (lwall[xb1[MAXWALLSB-1]] < 0) lwall[xb1[MAXWALLSB-1]] = 0;
        if (lwall[xb2[MAXWALLSB-1]] >= xspan) lwall[xb2[MAXWALLSB-1]] = xspan-1;

        if ((swapped^((cstat&4)>0)) > 0)
        {
            j = xspan-1;
            for(x=xb1[MAXWALLSB-1];x<=xb2[MAXWALLSB-1];x++)
                lwall[x] = j-lwall[x];
        }

        rx1[MAXWALLSB-1] = xp1; ry1[MAXWALLSB-1] = yp1;
        rx2[MAXWALLSB-1] = xp2; ry2[MAXWALLSB-1] = yp2;

        hplc = divscale19(xdimenscale,scan_left_depth[MAXWALLSB-1]);
        hinc = divscale19(xdimenscale,scan_right_depth[MAXWALLSB-1]);
        hinc = (hinc-hplc)/(xb2[MAXWALLSB-1]-xb1[MAXWALLSB-1]+1);

        z2 = tspr->z - ((yoff*tspr->yrepeat)<<2);
        if (cstat&128)
        {
            z2 += ((yspan*tspr->yrepeat)<<1);
            if (yspan&1) z2 += (tspr->yrepeat<<1);        // Odd yspans
        }
        z1 = z2 - ((yspan*tspr->yrepeat)<<2);

        globalorientation = 0;
        globalpicnum = tilenum;
        if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
        globalxpanning = 0L;
        globalypanning = 0L;
        globvis = globalvisibility;
        if (sec->visibility != 0)
            globvis = mulscale4(globvis,(long)((unsigned char)(sec->visibility+16)));
        globalshiftval = (picsiz[globalpicnum]>>4);
        if (pow2long[globalshiftval] != tilesizy[globalpicnum]) globalshiftval++;
        globalshiftval = 32-globalshiftval;
        globalyscale = divscale(512,tspr->yrepeat,globalshiftval-19);
        globalzd = (((globalposz-z1)*globalyscale)<<8);
        if ((cstat&8) > 0)
        {
            globalyscale = -globalyscale;
            globalzd = (((globalposz-z2)*globalyscale)<<8);
        }

        if (((sector_flags(sec->ceilingstat)&1) == 0) && (z1 < sec->ceilingz))
            z1 = sec->ceilingz;
        if (((sector_flags(sec->floorstat)&1) == 0) && (z2 > sec->floorz))
            z2 = sec->floorz;

        owallmost(uwall,(long)(MAXWALLSB-1),z1-globalposz);
        owallmost(dwall,(long)(MAXWALLSB-1),z2-globalposz);
        for(i=xb1[MAXWALLSB-1];i<=xb2[MAXWALLSB-1];i++)
            { swall[i] = (krecipasm(hplc)<<2); hplc += hinc; }

        for(i=smostwallcnt-1;i>=0;i--)
        {
            j = smostwall[i];

            if ((xb1[j] > xb2[MAXWALLSB-1]) || (xb2[j] < xb1[MAXWALLSB-1])) continue;

            dalx2 = xb1[j]; darx2 = xb2[j];
            if (max_depth(MAXWALLSB-1) >
                min_depth(j))
            {
                if (min_depth(MAXWALLSB-1) >
                    max_depth(j))
                {
                    x = 0x80000000;
                }
                else
                {
                    x = thewall[j]; xp1 = wall[x].x; yp1 = wall[x].y;
                    x = wall[x].point2; xp2 = wall[x].x; yp2 = wall[x].y;

                    z1 = (xp2-xp1)*(y1-yp1) - (yp2-yp1)*(x1-xp1);
                    z2 = (xp2-xp1)*(y2-yp1) - (yp2-yp1)*(x2-xp1);
                    if ((z1^z2) >= 0)
                        x = (z1+z2);
                    else
                    {
                        z1 = (x2-x1)*(yp1-y1) - (y2-y1)*(xp1-x1);
                        z2 = (x2-x1)*(yp2-y1) - (y2-y1)*(xp2-x1);

                        if ((z1^z2) >= 0)
                            x = -(z1+z2);
                        else
                        {
                            if ((xp2-xp1)*(tspr->y-yp1) == (tspr->x-xp1)*(yp2-yp1))
                            {
#if SPRITE_PASS == 4 || SPRITE_PASS == 10
                                if ((long)wall[thewall[j]].nextsector == (long)tspr->sectnum)
#else
                                if (wall[thewall[j]].nextsector == tspr->sectnum)
#endif
                                    x = 0x80000000;
                                else
                                    x = 0x7fffffff;
                            }
                            else
                            {     // Project the intersection.
                                x = (xp1-globalposx) + scale(xp2-xp1,z1,z1-z2);
                                y = (yp1-globalposy) + scale(yp2-yp1,z1,z1-z2);

                                yp1 = dmulscale14(x,cosglobalang,y,singlobalang);
                                if (yp1 > 0)
                                {
#if SPRITE_PASS == 6
                                    xp1 = dmulscale14(cosglobalang,y,singlobalang,-x);
#else
                                    xp1 = dmulscale14(y,cosglobalang,-x,singlobalang);
#endif

                                    x = halfxdimen + scale(xp1,halfxdimen,yp1);
                                    if (xp1 >= 0) x++;   // Correct for signed division

                                    if (z1 < 0)
                                        { if (dalx2 < x) dalx2 = x; }
                                    else
                                        { if (darx2 > x) darx2 = x; }
                                    x = 0x80000001;
                                }
                                else
                                    x = 0x7fffffff;
                            }
                        }
                    }
                }
                if (x < 0)
                {
                    if (dalx2 < xb1[MAXWALLSB-1]) dalx2 = xb1[MAXWALLSB-1];
                    if (darx2 > xb2[MAXWALLSB-1]) darx2 = xb2[MAXWALLSB-1];
                    switch(clip_type(i))
                    {
                        case 0:
                            if (dalx2 <= darx2)
                            {
                                if ((dalx2 == xb1[MAXWALLSB-1]) && (darx2 == xb2[MAXWALLSB-1])) goto done;
                                clearbufbyte((long)&dwall[dalx2],(darx2-dalx2+1)*sizeof(dwall[0]),0L);
                            }
                            break;
                        case 1:
                            k = smoststart[i] - xb1[j];
                            for(x=dalx2;x<=darx2;x++)
                                if (smost[k+x] > uwall[x]) uwall[x] = smost[k+x];
                            break;
                        case 2:
                            k = smoststart[i] - xb1[j];
                            for(x=dalx2;x<=darx2;x++)
                                if (smost[k+x] < dwall[x]) dwall[x] = smost[k+x];
                            break;
                    }
                }
            }
        }

        if ((picking_mode >= 1) && (picking_x >= xb1[MAXWALLSB-1]) && (picking_x <= xb2[MAXWALLSB-1]))
            if ((searchy >= uwall[picking_x]) && (searchy <= dwall[picking_x]))
            {
                searchsector = sectnum; searchwall = spritenum;
                searchstat = 3; searchit = 1;
            }

        if ((cstat&2) == 0)
            maskwallscan(xb1[MAXWALLSB-1],xb2[MAXWALLSB-1],uwall,dwall,swall,lwall);
        else
            transmaskwallscan(xb1[MAXWALLSB-1],xb2[MAXWALLSB-1]);
    }
    else if ((cstat&48) == 32)
    {
        /* A one-sided floor sprite is visible from only one side. */
        if ((cstat&64) != 0)
            if ((globalposz > tspr->z) == ((cstat&8)==0))
                goto done;

        if ((cstat&4) > 0) xoff = -xoff;
        if ((cstat&8) > 0) yoff = -yoff;
        xspan = tilesizx[tilenum];
        yspan = tilesizy[tilenum];

        // Rotate center point
        dax = tspr->x-globalposx;
        day = tspr->y-globalposy;
        rzi[0] = dmulscale10(cosglobalang,dax,singlobalang,day);
        rxi[0] = dmulscale10(cosglobalang,day,-singlobalang,dax);

        // Get top-left corner
        i = ((tspr->ang+2048-globalang)&2047);
        cosang = sintable[(i+512)&2047]; sinang = sintable[i];
        dax = ((xspan>>1)+xoff)*tspr->xrepeat;
        day = ((yspan>>1)+yoff)*tspr->yrepeat;
        rzi[0] += dmulscale12(sinang,dax,cosang,day);
        rxi[0] += dmulscale12(sinang,day,-cosang,dax);

        // Get other 3 corners
        dax = xspan*tspr->xrepeat;
        day = yspan*tspr->yrepeat;
        rzi[1] = rzi[0]-mulscale12(sinang,dax);
        rxi[1] = rxi[0]+mulscale12(cosang,dax);
        dax = -mulscale12(cosang,day);
        day = -mulscale12(sinang,day);
        rzi[2] = rzi[1]+dax; rxi[2] = rxi[1]+day;
        rzi[3] = rzi[0]+dax; rxi[3] = rxi[0]+day;

        // Put all points on same z
        ryi[0] = scale((tspr->z-globalposz),yxaspect,320<<8);
        if (ryi[0] == 0) goto done;
        ryi[3] = ryi[2] = ryi[1] = ryi[0];

        if ((cstat&4) == 0)
            { z = 0; z1 = 1; z2 = 3; }
        else
            { z = 1; z1 = 0; z2 = 2; }

        // Calculate globals for hline texture mapping function
        globalxpanning = (rxi[z]<<12);
        globalypanning = (rzi[z]<<12);
        globalzd = (ryi[z]<<12);

        dax = rzi[z1]-rzi[z]; day = rxi[z1]-rxi[z];
        bot = dmulscale8(dax,dax,day,day);
        if (((klabs(dax)>>13) >= bot) || ((klabs(day)>>13) >= bot)) goto done;
        globalx1 = divscale18(dax,bot);
        globalx2 = divscale18(day,bot);

        dax = rzi[z2]-rzi[z]; day = rxi[z2]-rxi[z];
        bot = dmulscale8(dax,dax,day,day);
        if (((klabs(dax)>>13) >= bot) || ((klabs(day)>>13) >= bot)) goto done;
        globaly1 = divscale18(dax,bot);
        globaly2 = divscale18(day,bot);

            if (ryi[0] < 0)   // If ceilsprite is above you, reverse order of points
        {
            i = rxi[1]; rxi[1] = rxi[3]; rxi[3] = i;
            i = rzi[1]; rzi[1] = rzi[3]; rzi[3] = i;
        }

        // Clip polygon in 3-space
        npoints = 4;

        // Clip the four edges in turn, alternating the input and output buffers.
        // Left edge
        npoints2 = 0;
        zzsgn = rxi[0]+rzi[0];
        for(z=0;z<npoints;z++)
        {
            zz = z+1; if (zz == npoints) zz = 0;
            zsgn = zzsgn; zzsgn = rxi[zz]+rzi[zz];
            if (zsgn >= 0)
            {
                rxi2[npoints2] = rxi[z]; ryi2[npoints2] = ryi[z]; rzi2[npoints2] = rzi[z];
                npoints2++;
            }
            if ((zsgn^zzsgn) < 0)
            {
                t = divscale30(zsgn,zsgn-zzsgn);
                rxi2[npoints2] = rxi[z] + mulscale30(t,rxi[zz]-rxi[z]);
                ryi2[npoints2] = ryi[z] + mulscale30(t,ryi[zz]-ryi[z]);
                rzi2[npoints2] = rzi[z] + mulscale30(t,rzi[zz]-rzi[z]);
                npoints2++;
            }
        }
        if (npoints2 <= 2) goto done;

        // Right edge
        npoints = 0;
        zzsgn = rxi2[0]-rzi2[0];
        for(z=0;z<npoints2;z++)
        {
            zz = z+1; if (zz == npoints2) zz = 0;
            zsgn = zzsgn; zzsgn = rxi2[zz]-rzi2[zz];
            if (zsgn <= 0)
            {
                rxi[npoints] = rxi2[z]; ryi[npoints] = ryi2[z]; rzi[npoints] = rzi2[z];
                npoints++;
            }
            if ((zsgn^zzsgn) < 0)
            {
                t = divscale30(zsgn,zsgn-zzsgn);
                rxi[npoints] = rxi2[z] + mulscale30(t,rxi2[zz]-rxi2[z]);
                ryi[npoints] = ryi2[z] + mulscale30(t,ryi2[zz]-ryi2[z]);
                rzi[npoints] = rzi2[z] + mulscale30(t,rzi2[zz]-rzi2[z]);
                npoints++;
            }
        }
        if (npoints <= 2) goto done;

        // Upper edge
        npoints2 = 0;
        zzsgn = ryi[0]*halfxdimen + (rzi[0]*(globalhoriz-0));
        for(z=0;z<npoints;z++)
        {
            zz = z+1; if (zz == npoints) zz = 0;
            zsgn = zzsgn; zzsgn = ryi[zz]*halfxdimen + (rzi[zz]*(globalhoriz-0));
            if (zsgn >= 0)
            {
                rxi2[npoints2] = rxi[z];
                ryi2[npoints2] = ryi[z];
                rzi2[npoints2] = rzi[z];
                npoints2++;
            }
            if ((zsgn^zzsgn) < 0)
            {
                t = divscale30(zsgn,zsgn-zzsgn);
                rxi2[npoints2] = rxi[z] + mulscale30(t,rxi[zz]-rxi[z]);
                ryi2[npoints2] = ryi[z] + mulscale30(t,ryi[zz]-ryi[z]);
                rzi2[npoints2] = rzi[z] + mulscale30(t,rzi[zz]-rzi[z]);
                npoints2++;
            }
        }
        if (npoints2 <= 2) goto done;

        // Lower edge
        npoints = 0;
        zzsgn = ryi2[0]*halfxdimen + (rzi2[0]*(globalhoriz-ydimen));
        for(z=0;z<npoints2;z++)
        {
            zz = z+1; if (zz == npoints2) zz = 0;
            zsgn = zzsgn; zzsgn = ryi2[zz]*halfxdimen + (rzi2[zz]*(globalhoriz-ydimen));
            if (zsgn <= 0)
            {
                rxi[npoints] = rxi2[z];
                ryi[npoints] = ryi2[z];
                rzi[npoints] = rzi2[z];
                npoints++;
            }
            if ((zsgn^zzsgn) < 0)
            {
                t = divscale30(zsgn,zsgn-zzsgn);
                rxi[npoints] = rxi2[z] + mulscale30(t,rxi2[zz]-rxi2[z]);
                ryi[npoints] = ryi2[z] + mulscale30(t,ryi2[zz]-ryi2[z]);
                rzi[npoints] = rzi2[z] + mulscale30(t,rzi2[zz]-rzi2[z]);
                npoints++;
            }
        }
        if (npoints <= 2) goto done;

        // Project onto screen
        lpoint = -1; lmax = 0x7fffffff;
        rpoint = -1; rmax = 0x80000000;
        for(z=0;z<npoints;z++)
        {
            xsi[z] = scale(rxi[z],xdimen<<15,rzi[z]) + (xdimen<<15);
            ysi[z] = scale(ryi[z],xdimen<<15,rzi[z]) + (globalhoriz<<16);
            if (xsi[z] < 0) xsi[z] = 0;
            if (xsi[z] > (xdimen<<16)) xsi[z] = (xdimen<<16);
            if (ysi[z] < ((long)0<<16)) ysi[z] = ((long)0<<16);
            if (ysi[z] > ((long)ydimen<<16)) ysi[z] = ((long)ydimen<<16);
            if (xsi[z] < lmax) lmax = xsi[z], lpoint = z;
            if (xsi[z] > rmax) rmax = xsi[z], rpoint = z;
        }

        // Get uwall arrays
        for(z=lpoint;z!=rpoint;z=zz)
        {
            zz = z+1; if (zz == npoints) zz = 0;

            dax1 = ((xsi[z]+65535)>>16);
            dax2 = ((xsi[zz]+65535)>>16);
            if (dax2 > dax1)
            {
                yinc = divscale16(ysi[zz]-ysi[z],xsi[zz]-xsi[z]);
                y = ysi[z] + mulscale16((dax1<<16)-xsi[z],yinc);
                qinterpolatedown16short((long)(&uwall[dax1]),dax2-dax1,y,yinc);
            }
        }

        // Get dwall arrays
        for(;z!=lpoint;z=zz)
        {
            zz = z+1; if (zz == npoints) zz = 0;

            dax1 = ((xsi[zz]+65535)>>16);
            dax2 = ((xsi[z]+65535)>>16);
            if (dax2 > dax1)
            {
                yinc = divscale16(ysi[zz]-ysi[z],xsi[zz]-xsi[z]);
                y = ysi[zz] + mulscale16((dax1<<16)-xsi[zz],yinc);
                qinterpolatedown16short((long)(&dwall[dax1]),dax2-dax1,y,yinc);
            }
        }

        lx = ((lmax+65535)>>16);
        rx = ((rmax+65535)>>16);
        for(x=lx;x<=rx;x++)
        {
            uwall[x] = max(uwall[x],startumost[x+windowx1]-windowy1);
            dwall[x] = min(dwall[x],startdmost[x+windowx1]-windowy1);
        }

        for(i=smostwallcnt-1;i>=0;i--)
        {
            j = smostwall[i];
            if ((xb1[j] > rx) || (xb2[j] < lx)) continue;
            if ((yp <= scan_left_depth[j]) && (yp <= scan_right_depth[j])) continue;

            x = thewall[j]; xp1 = wall[x].x; yp1 = wall[x].y;
            x = wall[x].point2; xp2 = wall[x].x; yp2 = wall[x].y;
            x = (xp2-xp1)*(tspr->y-yp1)-(tspr->x-xp1)*(yp2-yp1);
            if ((yp > scan_left_depth[j]) && (yp > scan_right_depth[j])) x = -1;
            if ((x >= 0) && ((x != 0) || (wall[thewall[j]].nextsector != tspr->sectnum))) continue;

            dalx2 = max(xb1[j],lx); darx2 = min(xb2[j],rx);

            switch(clip_type(i))
            {
                case 0:
                    if (dalx2 <= darx2)
                    {
                        if ((dalx2 == lx) && (darx2 == rx)) goto done;
                        clearbufbyte((long)&dwall[dalx2],(darx2-dalx2+1)*sizeof(dwall[0]),0L);
                    }
                    break;
                case 1:
                    k = smoststart[i] - xb1[j];
                    for(x=dalx2;x<=darx2;x++)
                        if (smost[k+x] > uwall[x]) uwall[x] = smost[k+x];
                    break;
                case 2:
                    k = smoststart[i] - xb1[j];
                    for(x=dalx2;x<=darx2;x++)
                        if (smost[k+x] < dwall[x]) dwall[x] = smost[k+x];
                    break;
            }
        }

        if ((picking_mode >= 1) && (picking_x >= lx) && (picking_x <= rx))
            if ((searchy >= uwall[picking_x]) && (searchy <= dwall[picking_x]))
            {
                searchsector = sectnum; searchwall = spritenum;
                searchstat = 3; searchit = 1;
            }

        globalorientation = cstat;
        globalpicnum = tilenum;
        if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;

        if (waloff[globalpicnum] == 0) loadtile(globalpicnum);
        setgotpic(globalpicnum);
        globalbufplc = waloff[globalpicnum];

        globvis = globalhisibility;
        if (sec->visibility != 0)
            globvis = mulscale4(globvis,(long)((unsigned char)(sec->visibility+16)));

        x = picsiz[globalpicnum]; y = ((x>>4)&15); x &= 15;
        if (pow2long[x] != xspan)
        {
            x++;
#if SPRITE_PASS == 4
            globalx1 = mulscale(xspan,globalx1,x);
            globalx2 = mulscale(xspan,globalx2,x);
#else
            globalx1 = mulscale(globalx1,xspan,x);
            globalx2 = mulscale(globalx2,xspan,x);
#endif
        }

        dax = globalxpanning; day = globalypanning;
#if SPRITE_PASS == 11
        globalxpanning = -dmulscale6(dax,globalx2,day,globalx1);
#else
        globalxpanning = -dmulscale6(globalx1,day,globalx2,dax);
#endif
#if SPRITE_PASS == 2
        globalypanning = -dmulscale6(globaly2,dax,globaly1,day);
#elif SPRITE_PASS == 9
        globalypanning = -dmulscale6(day,globaly1,dax,globaly2);
#else
        globalypanning = -dmulscale6(globaly1,day,globaly2,dax);
#endif

        globalx1 = (globalx1-globalx2)*halfxdimen;
        globaly1 = (globaly1-globaly2)*halfxdimen;

        if ((cstat&2) == 0)
            msethlineshift(x,y);
        else
            tsethlineshift(x,y);

        ceilspritescan(lx,rx-1);
    }

done:
#ifdef FATE_ENGINE_UNIT
    return;
#else
    release_sprite_frame();
    finish_drawsprite();
#endif
}
