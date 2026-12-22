// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* The opaque and masked wall scans share the timer call and epilogue.
 * The first clips against the current room, the second against the
 * original window bounds. A planar display needs one pass per plane. */
#define min(a, b) (((a) < (b)) ? (a) : (b))
#define max(a, b) (((a) > (b)) ? (a) : (b))
#define FP_OFF(p) ((long)(p))

extern short globalpicnum, globalshiftval;
extern long globalzd, globalyscale, globalxpanning, globalhoriz, globalpal, globalshade, globvis;
extern long windowx1, windowy1, ydimen, viewoffset, frameplace, chainplace;
extern short tilesizx[], tilesizy[], room_upper_clip[], room_lower_clip[], startumost[], startdmost[];
extern long vplce[4], vince[4], palookupoffse[4], bufplce[4], ylookup[];
extern long waloff[], pow2long[];
extern char chainstat, pow2char[], gotpic[], *palookup[];
extern unsigned char walock[], picsiz[];
#define umost room_upper_clip
#define dmost room_lower_clip

extern void loadtile(short);
extern long getpalookup(long, long);
extern void faketimerhandler(void);
extern long prevlineasm1(long, long, long, long, long, long);
#pragma aux prevlineasm1 parm [eax][ebx][ecx][edx][esi][edi];
extern long vlineasm1(long, long, long, long, long, long);
#pragma aux vlineasm1 parm [eax][ebx][ecx][edx][esi][edi];
extern long mvlineasm1(long, long, long, long, long, long);
#pragma aux mvlineasm1 parm [eax][ebx][ecx][edx][esi][edi];
extern long setupvlineasm(long);
#pragma aux setupvlineasm parm [eax];
extern long vlineasm4(long, long);
#pragma aux vlineasm4 parm [ecx][edi] modify [eax ebx ecx edx esi edi];
extern long setupmvlineasm(long);
#pragma aux setupmvlineasm parm [eax];
extern long mvlineasm4(long, long);
#pragma aux mvlineasm4 parm [ecx][edi] modify [eax ebx ecx edx esi edi];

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

extern long mulscale16(long, long);
#pragma aux mulscale16 = \
    "imul ebx" \
    "shrd eax, edx, 16" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

/* Keep the default promotions for the plane byte on the VGA port. */
extern void koutp();
#pragma aux koutp = \
    "out dx, al" \
    parm [edx][eax] \
    modify exact;

void wallscan(long x1, long x2, short *uwal, short *dwal, long *swal, long *lwal)
{
    long i, x, xinc, xinc3, startx, xnice, ynice, fpalookup, shade;
    long y1ve[4], y2ve[4], u4, d4, dax, z, p, tsizx, tsizy;
    char startplane, plane, bad;

    tsizx = tilesizx[globalpicnum];
    tsizy = tilesizy[globalpicnum];
    setgotpic(globalpicnum);
    if ((tsizx <= 0) || (tsizy <= 0)) return;
    if ((uwal[x1] > ydimen) && (uwal[x2] > ydimen)) return;
    if ((dwal[x1] < 0) && (dwal[x2] < 0)) return;

    if (waloff[globalpicnum] == 0) loadtile(globalpicnum);

    if (chainstat)
    {
        xinc = 4; xinc3 = 12;
        plane = pow2char[(x1+viewoffset)&3];
        startplane = plane;
        if ((x2-x1) < 4) startplane = pow2char[(x2+1+viewoffset)&3];
        koutp(0x3c5, plane);
    }
    else
    {
        xinc = 1; xinc3 = 3;
    }
    startx = x1;

    /* Power-of-two tiles wrap with a mask and scale with a shift. */
    xnice = (pow2long[picsiz[globalpicnum]&15] == tsizx);
    if (xnice) tsizx--;
    ynice = (pow2long[picsiz[globalpicnum]>>4] == tsizy);
    if (ynice) tsizy = (picsiz[globalpicnum]>>4);

    fpalookup = FP_OFF(palookup[globalpal]);

    setupvlineasm(globalshiftval);

    do
    {
        x = startx;
        while ((umost[x] > dmost[x]) && (x <= x2)) x += xinc;

        if (chainstat) p = ((x+viewoffset)>>2)+chainplace;
                     else p = x+frameplace+viewoffset;

        for(;(x<=x2)&&(x&3);x+=xinc, p++)
        {
            y1ve[0] = max(uwal[x], umost[x]);
            y2ve[0] = min(dwal[x], dmost[x]);
            if (y2ve[0] <= y1ve[0]) continue;

            palookupoffse[0] = fpalookup+(getpalookup((long)mulscale16(swal[x], globvis), globalshade)<<8);

            bufplce[0] = lwal[x] + globalxpanning;
            if (bufplce[0] >= tsizx) { if (xnice == 0) bufplce[0] %= tsizx; else bufplce[0] &= tsizx; }
            if (ynice == 0) bufplce[0] = (long)((unsigned long)bufplce[0] * tsizy); else bufplce[0] = (long)((unsigned long)bufplce[0] << tsizy);

            vince[0] = (long)((unsigned long)swal[x] * globalyscale);
            vplce[0] = (long)(globalzd + (unsigned long)vince[0] * (y1ve[0]-globalhoriz+1));

            vlineasm1(vince[0], palookupoffse[0], y2ve[0]-y1ve[0]-1, vplce[0], bufplce[0]+waloff[globalpicnum], p+ylookup[y1ve[0]]);
        }
        for(;x<=x2-xinc3;x+=(xinc<<2), p+=4)
        {
            /* A nonempty common band can use the four-column routine.
             * Empty lanes force separate calls for the surviving columns. */
            bad = 0;
            for(z=3, dax=x+xinc3;z>=0;z--,dax-=xinc)
            {
                y1ve[z] = max(uwal[dax], umost[dax]);
                y2ve[z] = min(dwal[dax], dmost[dax])-1;
                if (y2ve[z] < y1ve[z]) { bad += pow2char[z]; continue; }

                i = lwal[dax] + globalxpanning;
                if (i >= tsizx) { if (xnice == 0) i %= tsizx; else i &= tsizx; }
                if (ynice == 0) i = (long)((unsigned long)i * tsizy); else i = (long)((unsigned long)i << tsizy);
                bufplce[z] = waloff[globalpicnum]+i;

                vince[z] = (long)((unsigned long)swal[dax] * globalyscale);
                vplce[z] = (long)(globalzd + (unsigned long)vince[z] * (y1ve[z]-globalhoriz+1));
            }
            /* Compare the full register after accumulating four lane flags. */
            if ((long)bad == 15) continue;

            palookupoffse[0] = fpalookup+(getpalookup((long)mulscale16(swal[x], globvis), globalshade)<<8);
            palookupoffse[3] = fpalookup+(getpalookup((long)mulscale16(swal[x+xinc3], globvis), globalshade)<<8);

            if ((palookupoffse[0] == palookupoffse[3]) && ((long)(bad & 0x9) == 0))
            {
                palookupoffse[1] = palookupoffse[0];
                palookupoffse[2] = palookupoffse[0];
            }
            else
            {
                palookupoffse[1] = fpalookup+(getpalookup((long)mulscale16(swal[x+xinc], globvis), globalshade)<<8);
                palookupoffse[2] = fpalookup+(getpalookup((long)mulscale16(swal[x+(xinc<<1)], globvis), globalshade)<<8);
            }

            /* Draw single columns above and below the shared band. */
            u4 = max(max(y1ve[0], y1ve[1]), max(y1ve[2], y1ve[3]));
            d4 = min(min(y2ve[0], y2ve[1]), min(y2ve[2], y2ve[3]));

            if ((bad != 0) || (u4 >= d4))
            {
                if (!(long)(bad & 1)) prevlineasm1(vince[0], palookupoffse[0], y2ve[0]-y1ve[0], vplce[0], bufplce[0], ylookup[y1ve[0]]+p+0);
                if (!(long)(bad & 2)) prevlineasm1(vince[1], palookupoffse[1], y2ve[1]-y1ve[1], vplce[1], bufplce[1], ylookup[y1ve[1]]+p+1);
                if (!(long)(bad & 4)) prevlineasm1(vince[2], palookupoffse[2], y2ve[2]-y1ve[2], vplce[2], bufplce[2], ylookup[y1ve[2]]+p+2);
                if (!(long)(bad & 8)) prevlineasm1(vince[3], palookupoffse[3], y2ve[3]-y1ve[3], vplce[3], bufplce[3], ylookup[y1ve[3]]+p+3);
                continue;
            }

            if (u4 > y1ve[0]) vplce[0] = prevlineasm1(vince[0], palookupoffse[0], u4-y1ve[0]-1, vplce[0], bufplce[0], ylookup[y1ve[0]]+p+0);
            if (u4 > y1ve[1]) vplce[1] = prevlineasm1(vince[1], palookupoffse[1], u4-y1ve[1]-1, vplce[1], bufplce[1], ylookup[y1ve[1]]+p+1);
            if (u4 > y1ve[2]) vplce[2] = prevlineasm1(vince[2], palookupoffse[2], u4-y1ve[2]-1, vplce[2], bufplce[2], ylookup[y1ve[2]]+p+2);
            if (u4 > y1ve[3]) vplce[3] = prevlineasm1(vince[3], palookupoffse[3], u4-y1ve[3]-1, vplce[3], bufplce[3], ylookup[y1ve[3]]+p+3);

            if (d4 >= u4) vlineasm4(d4-u4+1, ylookup[u4]+p);

            i = p+ylookup[d4+1];
            if (y2ve[0] > d4) prevlineasm1(vince[0], palookupoffse[0], y2ve[0]-d4-1, vplce[0], bufplce[0], i+0);
            if (y2ve[1] > d4) prevlineasm1(vince[1], palookupoffse[1], y2ve[1]-d4-1, vplce[1], bufplce[1], i+1);
            if (y2ve[2] > d4) prevlineasm1(vince[2], palookupoffse[2], y2ve[2]-d4-1, vplce[2], bufplce[2], i+2);
            if (y2ve[3] > d4) prevlineasm1(vince[3], palookupoffse[3], y2ve[3]-d4-1, vplce[3], bufplce[3], i+3);
        }
        for(;x<=x2;x+=xinc, p++)
        {
            y1ve[0] = max(uwal[x], umost[x]);
            y2ve[0] = min(dwal[x], dmost[x]);
            if (y2ve[0] <= y1ve[0]) continue;

            palookupoffse[0] = fpalookup+(getpalookup((long)mulscale16(swal[x], globvis), globalshade)<<8);

            bufplce[0] = lwal[x] + globalxpanning;
            if (bufplce[0] >= tsizx) { if (xnice == 0) bufplce[0] %= tsizx; else bufplce[0] &= tsizx; }
            if (ynice == 0) bufplce[0] = (long)((unsigned long)bufplce[0] * tsizy); else bufplce[0] = (long)((unsigned long)bufplce[0] << tsizy);

            vince[0] = (long)((unsigned long)swal[x] * globalyscale);
            vplce[0] = (long)(globalzd + (unsigned long)vince[0] * (y1ve[0]-globalhoriz+1));

            vlineasm1(vince[0], palookupoffse[0], y2ve[0]-y1ve[0]-1, vplce[0], bufplce[0]+waloff[globalpicnum], p+ylookup[y1ve[0]]);
        }

        if (chainstat)
        {
            plane <<= 1;
            if ((long)plane == 16) plane = 1;
            koutp(0x3c5, plane);
            startx++;
        }
    }
    while ((xinc == 4) && (plane != startplane));
    faketimerhandler();
}

void maskwallscan(long x1, long x2, short *uwal, short *dwal, long *swal, long *lwal)
{
    long i, x, xinc, xinc3, startx, xnice, ynice, fpalookup, shade;
    long y1ve[4], y2ve[4], u4, d4, dax, z, p, tsizx, tsizy;
    char startplane, plane, bad;

    tsizx = tilesizx[globalpicnum];
    tsizy = tilesizy[globalpicnum];
    setgotpic(globalpicnum);
    if ((tsizx <= 0) || (tsizy <= 0)) return;
    if ((uwal[x1] > ydimen) && (uwal[x2] > ydimen)) return;
    if ((dwal[x1] < 0) && (dwal[x2] < 0)) return;

    if (waloff[globalpicnum] == 0) loadtile(globalpicnum);

    if (chainstat != 0)
    {
        xinc = 4; xinc3 = 12;
        plane = pow2char[(viewoffset+x1)&3];
        startplane = plane;
        if (x2-x1 < 4) startplane = pow2char[(x2+1+viewoffset)&3];
        koutp(0x3c5, plane);
    }
    else
    {
        xinc = 1; xinc3 = 3;
    }
    startx = x1;

    /* Power-of-two tiles wrap with a mask and scale with a shift. */
    xnice = (pow2long[picsiz[globalpicnum]&15] == tsizx);
    if (xnice) tsizx = (tsizx-1);
    ynice = (pow2long[picsiz[globalpicnum]>>4] == tsizy);
    if (ynice) tsizy = (picsiz[globalpicnum]>>4);

    fpalookup = FP_OFF(palookup[globalpal]);

    setupmvlineasm(globalshiftval);

    do
    {
        x = startx;
        while ((startumost[x+windowx1] > startdmost[x+windowx1]) && (x <= x2)) x += xinc;

        if (chainstat != 0)
            p = ((x+viewoffset)>>2)+chainplace;
        else
            p = x+frameplace+viewoffset;

        for(;(x<=x2)&&(x&3);x+=xinc, p++)
        {
            y1ve[0] = max(uwal[x], startumost[x+windowx1]-windowy1);
            y2ve[0] = min(dwal[x], startdmost[x+windowx1]-windowy1);
            if (y2ve[0] <= y1ve[0]) continue;

            palookupoffse[0] = fpalookup+(getpalookup((long)mulscale16(swal[x], globvis), globalshade)<<8);

            bufplce[0] = lwal[x] + globalxpanning;
            if (bufplce[0] >= tsizx) { if (xnice == 0) bufplce[0] %= tsizx; else bufplce[0] &= tsizx; }
            if (ynice == 0) bufplce[0] = (long)((unsigned long)bufplce[0] * tsizy); else bufplce[0] = (long)((unsigned long)bufplce[0] << tsizy);

            vince[0] = (long)((unsigned long)swal[x] * globalyscale);
            vplce[0] = (long)(globalzd + (unsigned long)vince[0] * (y1ve[0]-globalhoriz+1));

            mvlineasm1(vince[0], palookupoffse[0], y2ve[0]-y1ve[0]-1, vplce[0], bufplce[0]+waloff[globalpicnum], p+ylookup[y1ve[0]]);
        }
        for(;x<=x2-xinc3;x+=(xinc<<2), p+=4)
        {
            /* A nonempty common band can use the four-column routine.
             * Empty lanes force separate calls for the surviving columns. */
            bad = 0;
            for(z=3, dax=x+xinc3;z>=0;z--,dax-=xinc)
            {
                y1ve[z] = max(uwal[dax], startumost[dax+windowx1]-windowy1);
                y2ve[z] = min(dwal[dax], startdmost[dax+windowx1]-windowy1)-1;

                if (y2ve[z] < y1ve[z]) { bad += pow2char[z]; continue; }

                i = lwal[dax] + globalxpanning;
                if (i >= tsizx) { if (xnice == 0) i %= tsizx; else i &= tsizx; }
                if (ynice == 0) i = (long)((unsigned long)i * tsizy); else i = (long)((unsigned long)i << tsizy);
                bufplce[z] = waloff[globalpicnum]+i;

                vince[z] = (long)((unsigned long)swal[dax] * globalyscale);
                vplce[z] = (long)(globalzd + (unsigned long)vince[z] * (y1ve[z]-globalhoriz+1));
            }
            if ((long)bad == 15) continue;

            palookupoffse[0] = fpalookup+(getpalookup((long)mulscale16(swal[x], globvis), globalshade)<<8);
            palookupoffse[3] = fpalookup+(getpalookup((long)mulscale16(swal[x+xinc3], globvis), globalshade)<<8);

            if ((palookupoffse[0] == palookupoffse[3]) && ((long)(bad & 0x9) == 0))
            {
                palookupoffse[1] = palookupoffse[0];
                palookupoffse[2] = palookupoffse[0];
            }
            else
            {
                palookupoffse[1] = fpalookup+(getpalookup((long)mulscale16(swal[x+xinc], globvis), globalshade)<<8);
                palookupoffse[2] = fpalookup+(getpalookup((long)mulscale16(swal[x+xinc*2], globvis), globalshade)<<8);
            }

            /* Draw single columns above and below the shared band. */
            u4 = max(max(y1ve[0], y1ve[1]), max(y1ve[2], y1ve[3]));
            d4 = min(min(y2ve[0], y2ve[1]), min(y2ve[2], y2ve[3]));

            if ((bad > 0) || (u4 >= d4))
            {
                if (!(long)(bad & 1)) mvlineasm1(vince[0], palookupoffse[0], y2ve[0]-y1ve[0], vplce[0], bufplce[0], ylookup[y1ve[0]]+p+0);
                if (!(long)(bad & 2)) mvlineasm1(vince[1], palookupoffse[1], y2ve[1]-y1ve[1], vplce[1], bufplce[1], ylookup[y1ve[1]]+p+1);
                if (!(long)(bad & 4)) mvlineasm1(vince[2], palookupoffse[2], y2ve[2]-y1ve[2], vplce[2], bufplce[2], ylookup[y1ve[2]]+p+2);
                if (!(long)(bad & 8)) mvlineasm1(vince[3], palookupoffse[3], y2ve[3]-y1ve[3], vplce[3], bufplce[3], ylookup[y1ve[3]]+p+3);
                continue;
            }

            if (u4 > y1ve[0]) vplce[0] = mvlineasm1(vince[0], palookupoffse[0], u4-y1ve[0]-1, vplce[0], bufplce[0], ylookup[y1ve[0]]+p+0);
            if (u4 > y1ve[1]) vplce[1] = mvlineasm1(vince[1], palookupoffse[1], u4-y1ve[1]-1, vplce[1], bufplce[1], ylookup[y1ve[1]]+p+1);
            if (u4 > y1ve[2]) vplce[2] = mvlineasm1(vince[2], palookupoffse[2], u4-y1ve[2]-1, vplce[2], bufplce[2], ylookup[y1ve[2]]+p+2);
            if (u4 > y1ve[3]) vplce[3] = mvlineasm1(vince[3], palookupoffse[3], u4-y1ve[3]-1, vplce[3], bufplce[3], ylookup[y1ve[3]]+p+3);

            if (d4 >= u4) mvlineasm4(d4-u4+1, ylookup[u4]+p);

            i = p+ylookup[d4+1];
            if (y2ve[0] > d4) mvlineasm1(vince[0], palookupoffse[0], y2ve[0]-d4-1, vplce[0], bufplce[0], i+0);
            if (y2ve[1] > d4) mvlineasm1(vince[1], palookupoffse[1], y2ve[1]-d4-1, vplce[1], bufplce[1], i+1);
            if (y2ve[2] > d4) mvlineasm1(vince[2], palookupoffse[2], y2ve[2]-d4-1, vplce[2], bufplce[2], i+2);
            if (y2ve[3] > d4) mvlineasm1(vince[3], palookupoffse[3], y2ve[3]-d4-1, vplce[3], bufplce[3], i+3);
        }
        for(;x<=x2;x+=xinc, p++)
        {
            y1ve[0] = max(uwal[x], startumost[x+windowx1]-windowy1);
            y2ve[0] = min(dwal[x], startdmost[x+windowx1]-windowy1);
            if (y2ve[0] <= y1ve[0]) continue;

            palookupoffse[0] = fpalookup+(getpalookup((long)mulscale16(swal[x], globvis), globalshade)<<8);

            bufplce[0] = lwal[x] + globalxpanning;
            if (bufplce[0] >= tsizx) { if (xnice == 0) bufplce[0] %= tsizx; else bufplce[0] &= tsizx; }
            if (ynice == 0) bufplce[0] = (long)((unsigned long)bufplce[0] * tsizy); else bufplce[0] = (long)((unsigned long)bufplce[0] << tsizy);

            vince[0] = (long)((unsigned long)swal[x] * globalyscale);
            vplce[0] = (long)(globalzd + (unsigned long)vince[0] * (y1ve[0]-globalhoriz+1));

            mvlineasm1(vince[0], palookupoffse[0], y2ve[0]-y1ve[0]-1, vplce[0], bufplce[0]+waloff[globalpicnum], p+ylookup[y1ve[0]]);
        }
        if (chainstat != 0)
        {
            plane <<= 1;
            if ((long)plane == 16)
                plane = 1;
            koutp(0x3c5, plane);
            startx++;
        }
    } while (xinc == 4 && plane != startplane);
    faketimerhandler();
}
