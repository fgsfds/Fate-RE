// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Whole-unit slope renderer. See docs/BUILD-SOURCE-REFERENCES.md. */
#include "bgeom.h"
#include "scale4.h"

#define BITSOFPRECISION 3
#define min(a, b) (((a) < (b)) ? (a) : (b))
#define max(a, b) (((a) > (b)) ? (a) : (b))
#define FP_OFF(x) ((long)(x))

extern long asm1, asm3, chainplace, cosglobalang, singlobalang, globalhoriz;
extern long frameplace, viewoffset, globalposx, globalposy, globalposz;
extern long globalorientation, globalpal, globalshade, globalvisibility;
extern long globalx, globalx1, globalx2, globalx3, globaly, globaly1, globaly2, globaly3;
extern long globalz, globalzd, globalzx, globvis, halfxdimen, picanm[];
extern long fpuasm, reciptable[], slopalookup[], waloff[], xdimenrecip, xdimenscale;
extern long xdimscale, ydimen, ylookup[];
extern char *palookup[], chainstat, gotpic[], pow2char[];
extern unsigned char picsiz[], walock[];
extern short globalpicnum, tilesizx[], tilesizy[], umost[], dmost[], uplc[], dplc[];
extern unsigned short sqrtable[];
extern int animateoffs(short, short);
extern long getflorzofslope(short, long, long);
extern long getceilzofslope(short, long, long);
extern void loadtile(short);
extern void faketimerhandler(void);
extern int getpalookup(long, long);
extern void setupslopevlin(long, long, long);
#pragma aux setupslopevlin parm [eax][ebx][ecx] modify [edx];
extern void slopevlin(long, long, long, long, long, long);
#pragma aux slopevlin parm [eax][ebx][ecx][edx][esi][edi];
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

/* This revision uses the x87 exponent and the 10-bit fixed-point table. */
extern long nsqrtasm(long);
#pragma aux nsqrtasm = \
    "mov fpuasm, eax" \
    "fild dword ptr fpuasm" \
    "fstp dword ptr fpuasm" \
    "mov bl, byte ptr [fpuasm+3]" \
    "sub bl, 0x44" \
    "jge short over2048" \
    "xor ebx, ebx" \
    "mov bx, word ptr sqrtable[eax*2]" \
    "jmp short end" \
    "over2048: lea ecx, [ebx*2]" \
    "shr eax, cl" \
    "mov cl, bl" \
    "xor ebx, ebx" \
    "mov bx, word ptr sqrtable[eax*2]" \
    "shl ebx, cl" \
    "end: shr ebx, 10" \
    parm nomemory [eax] \
    modify exact [eax ebx ecx] \
    value [ebx];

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

extern void koutp(long, long);
#pragma aux koutp = "out dx, al" parm [edx][eax] modify exact [];
extern long dmulscale16(long, long, long, long);
#pragma aux dmulscale16 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 16" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

extern long dmulscale17(long, long, long, long);
#pragma aux dmulscale17 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 17" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

extern long dmulscale25(long, long, long, long);
#pragma aux dmulscale25 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 25" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

extern long dmulscale9(long, long, long, long);
#pragma aux dmulscale9 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 9" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

extern long mulscale10(long, long);
#pragma aux mulscale10 = \
    "imul ebx" \
    "shrd eax, edx, 10" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale12(long, long);
#pragma aux mulscale12 = \
    "imul ebx" \
    "shrd eax, edx, 12" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale13(long, long);
#pragma aux mulscale13 = \
    "imul ebx" \
    "shrd eax, edx, 13" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale14(long, long);
#pragma aux mulscale14 = \
    "imul ebx" \
    "shrd eax, edx, 14" \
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

extern long mulscale20(long, long);
#pragma aux mulscale20 = \
    "imul ebx" \
    "shrd eax, edx, 20" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale21(long, long);
#pragma aux mulscale21 = \
    "imul ebx" \
    "shrd eax, edx, 21" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale24(long, long);
#pragma aux mulscale24 = \
    "imul ebx" \
    "shrd eax, edx, 24" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale27(long, long);
#pragma aux mulscale27 = \
    "imul ebx" \
    "shrd eax, edx, 27" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale28(long, long);
#pragma aux mulscale28 = \
    "imul ebx" \
    "shrd eax, edx, 28" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

void grouscan(long dax1, long dax2, short sectnum, char dastat)
{
    long i, j, l, x, y, dx, dy, wx, wy, y1, y2, daz;
    long daslope, dasqr;
    long shoffs, shinc, m1, m2, *mptr1, *mptr2, *nptr1, *nptr2;
    walltype *wal;
    sectortype *sec;

    sec = &sector[sectnum];

    if (dastat == 0)
    {
        if (globalposz <= getceilzofslope(sectnum, globalposx, globalposy))
            return;
        globalorientation = sec->ceilingstat;
        globalpicnum = sec->ceilingpicnum;
        globalshade = sec->ceilingshade;
        globalpal = sec->ceilingpal;
        daslope = sec->ceilingheinum;
        daz = sec->ceilingz;
    }
    else
    {
        if (globalposz >= getflorzofslope(sectnum, globalposx, globalposy))
            return;
        globalorientation = sec->floorstat;
        globalpicnum = sec->floorpicnum;
        globalshade = sec->floorshade;
        globalpal = sec->floorpal;
        daslope = sec->floorheinum;
        daz = sec->floorz;
    }

    if ((picanm[globalpicnum]&192) != 0) globalpicnum += animateoffs(globalpicnum, sectnum);
    if ((tilesizx[globalpicnum] <= 0) || (tilesizy[globalpicnum] <= 0)) return;
    if (waloff[globalpicnum] == 0) loadtile(globalpicnum);
    setgotpic(globalpicnum);

    wal = &wall[sec->wallptr];
    wx = wall[wal->point2].x - wal->x;
    wy = wall[wal->point2].y - wal->y;
    dasqr = krecipasm(nsqrtasm(wx*wx+wy*wy));
    i = mulscale21(daslope, dasqr);
    wx *= i; wy *= i;

    /* Gradients along the scan and the depth at the first screen column. */
    globalx = -mulscale19(singlobalang, xdimenrecip);
    globaly = mulscale19(cosglobalang, xdimenrecip);
    globalx1 = (globalposx<<8);
    globaly1 = -(globalposy<<8);
    i = (dax1-halfxdimen)*xdimenrecip;
    globalx2 = (cosglobalang<<4) - mulscale27(singlobalang, i);
    globaly2 = (singlobalang<<4) + mulscale27(cosglobalang, i);
    globalzd = (xdimscale<<9);
    globalzx = -dmulscale17(wx, globaly2, -wy, globalx2) + mulscale10(1-globalhoriz, globalzd);
    globalz = -dmulscale25(wx, globaly, -wy, globalx);

    /* For wall alignment, rotate the mapping into the first wall basis. */
    if (globalorientation & 64)
    {
        dx = mulscale14(wall[wal->point2].x-wal->x, dasqr);
        dy = mulscale14(wall[wal->point2].y-wal->y, dasqr);

        i = nsqrtasm(daslope*daslope+16777216);

        x = globalx; y = globaly;
        globalx = dmulscale16(x, dx, y, dy);
        globaly = mulscale12(dmulscale16(-y, dx, x, dy), i);

        x = ((wal->x-globalposx)<<8); y = ((wal->y-globalposy)<<8);
        globalx1 = dmulscale16(-x, dx, -y, dy);
        globaly1 = mulscale12(dmulscale16(-y, dx, x, dy), i);

        x = globalx2; y = globaly2;
        globalx2 = dmulscale16(x, dx, y, dy);
        globaly2 = mulscale12(dmulscale16(-y, dx, x, dy), i);
    }
    if (globalorientation&0x4)
    {
        i = globalx; globalx = -globaly; globaly = -i;
        i = globalx1; globalx1 = globaly1; globaly1 = i;
        i = globalx2; globalx2 = -globaly2; globaly2 = -i;
    }
    if (globalorientation&0x10) { globalx1 = -globalx1, globalx2 = -globalx2, globalx = -globalx; }
    if (globalorientation&0x20) { globaly1 = -globaly1, globaly2 = -globaly2, globaly = -globaly; }

    daz = dmulscale9(wx, globalposy-wal->y, -wy, globalposx-wal->x) + ((daz-globalposz)<<8);
    globalx2 = mulscale20(globalx2, daz); globalx = mulscale28(globalx, daz);
    globaly2 = mulscale20(globaly2, -daz); globaly = mulscale28(globaly, -daz);

    /* Texture dimensions are stored as a pair of log2 sizes. */
    i = 8-(picsiz[globalpicnum]&15); j = 8-(picsiz[globalpicnum]>>4);
    if (globalorientation&8) { i++; j++; }
    globalx1 <<= (i+12); globalx2 <<= i; globalx <<= i;
    globaly1 <<= (j+12); globaly2 <<= j; globaly <<= j;

    if (dastat == 0)
    {
        globalx1 += (((long)sec->ceilingxpanning)<<24);
        globaly1 += (((long)sec->ceilingypanning)<<24);
    }
    else
    {
        globalx1 += (((long)sec->floorxpanning)<<24);
        globaly1 += (((long)sec->floorypanning)<<24);
    }

    asm1 = -(globalzd>>(16-BITSOFPRECISION));

    globvis = globalvisibility;
    if (sec->visibility != 0) globvis = mulscale4(globvis, (long)((unsigned char)(sec->visibility+16)));
    globvis = mulscale13(globvis, daz);
    globvis = mulscale16(globvis, xdimscale);
    j = FP_OFF(palookup[globalpal]);

    setupslopevlin(((long)(picsiz[globalpicnum]&15))+(((long)(picsiz[globalpicnum]>>4))<<8),
                   waloff[globalpicnum], -ylookup[1]);

    l = (globalzd>>16);

    shinc = mulscale16(globalz, xdimenscale);
    if (shinc > 0) shoffs = 4 << 15;
    else shoffs = (2044 - ydimen) << 15;
    if (dastat == 0) y1 = umost[dax1];
    else y1 = max(umost[dax1], dplc[dax1]);
    m1 = mulscale16(y1, globalzd) + (globalzx>>6);
    /* Keep the first shade sample on the far side of the horizon. */
    if (globalzd > 0) m1 += globalzd >> 16;
    else m1 -= globalzd >> 16;
    m2 = m1+l;
    mptr1 = (long *)&slopalookup[y1+(shoffs>>15)]; mptr2 = mptr1+1;

    /* Extend the cached shade span only when the visible column needs it. */
    for (x = dax1; x <= dax2; x++)
    {
        if (dastat == 0) { y1 = umost[x]; y2 = min(dmost[x], uplc[x])-1; }
        else             { y1 = max(umost[x], dplc[x]); y2 = dmost[x]-1; }
        if (y1 <= y2)
        {
            nptr1 = (long *)&slopalookup[y1+(shoffs>>15)];
            nptr2 = (long *)&slopalookup[y2+(shoffs>>15)];
            while (nptr1 <= mptr1)
            {
                *mptr1-- = j + (getpalookup((long)mulscale24(krecipasm(m1), globvis), globalshade)<<8);
                m1 -= l;
            }
            while (nptr2 >= mptr2)
            {
                *mptr2++ = j + (getpalookup((long)mulscale24(krecipasm(m2), globvis), globalshade)<<8);
                m2 += l;
            }

            globalx3 = (globalx2>>10);
            globaly3 = (globaly2>>10);
            asm3 = mulscale16(y2, globalzd) + (globalzx>>6);
            if (chainstat != 0)
            {
                koutp(0x3c5, pow2char[(x+viewoffset)&3]);
                slopevlin(ylookup[y2]+((x+viewoffset)>>2)+chainplace,
                          krecipasm(asm3>>3), (long)nptr2, y2-y1+1, globalx1, globaly1);
            }
            else
                slopevlin(ylookup[y2]+x+frameplace+viewoffset,
                          krecipasm(asm3>>3), (long)nptr2, y2-y1+1, globalx1, globaly1);

            if ((x&15) == 0) faketimerhandler();
        }
        globalx2 += globalx;
        globaly2 += globaly;
        globalzx += globalz;
        shoffs += shinc;
    }
}
