// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Rotated sprite dispatch and drawing. See docs/BUILD-SOURCE-REFERENCES.md. */
#define min(a,b) (((a) < (b)) ? (a) : (b))
#define max(a,b) (((a) > (b)) ? (a) : (b))
/* Keep comparison operands at full width. Watcom 10.5 otherwise folds
 * flag tests into byte instructions and changes register allocation. */
#define TEST_VALUE(x) ((unsigned)(x))
#define MAXPERMS 512
#define FP_OFF(p) ((long)(p))

typedef struct
{
    long sx, sy, z;
    short a, picnum;
    signed char dashade;
    char dapalnum, dastat, pagesleft;
    long cx1, cy1, cx2, cy2;
} permfifotype;

extern permfifotype permfifo[];
extern long permhead, permtail, numpages, beforedrawrooms;
extern char permanentupdate, video_backend, chainstat;
extern long page, chainplace, frameplace, buffermode, origbuffermode, transarea;
extern long picanm[], waloff[], ylookup[], rx1[], ry1[], lastx[];
extern long vplce[], vince[], palookupoffse[], bufplce[];
extern long xdim, xdimen, xdimenscale, xyaspect, yxaspect;
extern short numpalookups, tilesizx[], tilesizy[], sintable[];
extern short startumost[], startdmost[], uplc[], dplc[];
extern char walock[], gotpic[], pow2char[], *palookup[];

/* The tile number and animation seed use signed 16-bit arguments. */
extern long animateoffs(short, short);
extern long clippoly4(long, long, long, long);
extern void loadtile(short);
extern void setactivepage(long);
extern void faketimerhandler(void);

extern void msetupspritevline(long, long, long, long, long, long);
#pragma aux msetupspritevline parm [eax][ebx][ecx][edx][esi][edi];
extern void mspritevline(long, long, long, long, long, long);
#pragma aux mspritevline parm [eax][ebx][ecx][edx][esi][edi];
extern long mvlineasm1(long, long, long, long, long, long);
#pragma aux mvlineasm1 parm [eax][ebx][ecx][edx][esi][edi];
extern long mvlineasm4(long, long);
#pragma aux mvlineasm4 parm [ecx][edi] modify [eax ebx ecx edx esi edi];
extern long prevlineasm1(long, long, long, long, long, long);
#pragma aux prevlineasm1 parm [eax][ebx][ecx][edx][esi][edi];
extern long qrhlineasm4(long, long, long, long, long, long);
#pragma aux qrhlineasm4 parm [eax][ebx][ecx][edx][esi][edi];
extern long rhlineasm4(long, long, long, long, long, long);
#pragma aux rhlineasm4 parm [eax][ebx][ecx][edx][esi][edi];
extern long rmhlineasm4(long, long, long, long, long, long);
#pragma aux rmhlineasm4 parm [eax][ebx][ecx][edx][esi][edi];
extern long settransnormal();
#pragma aux settransnormal parm;
extern long settransreverse();
#pragma aux settransreverse parm;
extern long setupmvlineasm(long);
#pragma aux setupmvlineasm parm [eax];
extern long setupqrhlineasm4(long, long, long, long, long, long);
#pragma aux setupqrhlineasm4 parm [eax][ebx][ecx][edx][esi][edi];
extern long setuprhlineasm4(long, long, long, long, long, long);
#pragma aux setuprhlineasm4 parm [eax][ebx][ecx][edx][esi][edi];
extern long setuprmhlineasm4(long, long, long, long, long, long);
#pragma aux setuprmhlineasm4 parm [eax][ebx][ecx][edx][esi][edi];
extern void setupspritevline(long, long, long, long, long, long);
#pragma aux setupspritevline parm [eax][ebx][ecx][edx][esi][edi];
extern long setupvlineasm(long);
#pragma aux setupvlineasm parm [eax];
extern void spritevline(long, long, long, long, long, long);
#pragma aux spritevline parm [eax][ebx][ecx][edx][esi][edi];
extern void tsetupspritevline(long, long, long, long, long, long);
#pragma aux tsetupspritevline parm [eax][ebx][ecx][edx][esi][edi];
extern void tspritevline(long, long, long, long, long, long);
#pragma aux tspritevline parm [eax][ebx][ecx][edx][esi][edi];
extern long vlineasm4(long, long);
#pragma aux vlineasm4 parm [ecx][edi] modify [eax ebx ecx edx esi edi];

extern long scale(long, long, long);
#pragma aux scale = \
    "imul ebx" \
    "idiv ecx" \
    parm nomemory [eax][ebx][ecx] \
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

extern long divscale16(long, long);
#pragma aux divscale16 = \
    "mov edx, eax" \
    "sar edx, 16" \
    "shl eax, 16" \
    "idiv ebx" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long divscale32(long, long);
#pragma aux divscale32 = \
    "xor eax, eax" \
    "idiv ebx" \
    parm nomemory [edx][ebx] \
    modify exact [eax edx];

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

extern void koutpw(long, long);
#pragma aux koutpw = \
    "out dx, ax" \
    parm [edx][eax] \
    modify exact [];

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

void dorotatesprite(long sx, long sy, long z, short a, short picnum,
                    signed char dashade, char dapalnum, char dastat,
                    long cx1, long cy1, long cx2, long cy2);

/* This engine always submits the sprite first. A persistent sprite
 * may then enter the page queue. Compiling both functions together
 * lets the renderer share this function's final pops and return. */
void rotatesprite(long sx, long sy, long z, short a, short picnum,
                    signed char dashade, char dapalnum, char dastat,
                    long cx1, long cy1, long cx2, long cy2)
{
    long i;
    permfifotype *per, *per2;

    if ((cx1 > cx2) || (cy1 > cy2)) return;
    if (z <= 16) return;
    if (picanm[picnum]&192) picnum += animateoffs(picnum,49152);
    if ((tilesizx[picnum] <= 0) || (tilesizy[picnum] <= 0)) return;

    dorotatesprite(sx,sy,z,a,picnum,dashade,dapalnum,dastat,cx1,cy1,cx2,cy2);

    if (TEST_VALUE(dastat&128) == 0) return;
    if (numpages >= 2)
    {
        per = &permfifo[permhead];
        per->sx = sx; per->sy = sy; per->z = z; per->a = a;
        per->picnum = picnum;
        per->dashade = dashade; per->dapalnum = dapalnum;
        per->dastat = dastat;
        per->pagesleft = numpages+((beforedrawrooms&1)<<7);
        per->cx1 = cx1; per->cy1 = cy1; per->cx2 = cx2; per->cy2 = cy2;

        /* Retire queued copies hidden by this opaque sprite. */
        if (TEST_VALUE(dastat&64))
        {
            for(i=permtail;i!=permhead;i=((i+1)&(MAXPERMS-1)))
            {
                per2 = &permfifo[i];
                if (TEST_VALUE(per2->pagesleft&127) == 0) continue;
                if (per2->sx != per->sx) continue;
                if (per2->sy != per->sy) continue;
                if (per2->z != per->z) continue;
                if (per2->a != per->a) continue;
                if (tilesizx[per2->picnum] > tilesizx[per->picnum]) continue;
                if (tilesizy[per2->picnum] > tilesizy[per->picnum]) continue;
                if (per2->cx1 < per->cx1) continue;
                if (per2->cy1 < per->cy1) continue;
                if (per2->cx2 > per->cx2) continue;
                if (per2->cy2 > per->cy2) continue;
                per2->pagesleft = 0;
            }
        }

        permhead = ((permhead+1)&(MAXPERMS-1));
    }
    else
        permanentupdate = 1;
}

/* A single column can precede or follow the common four-column run. */
#define COLUMN(draw, slot, count, dest) \
    draw(vince[slot], palookupoffse[slot], (count), vplce[slot], bufplce[slot], (dest))

/* Finish a horizontal span when the scan reaches its right edge.
 * Both arguments are local coordinates without side effects. */
#define DRAW_ROW(endx, row) \
    do { \
        bx += xv*((row)-oy); \
        by += yv*((row)-oy); \
        oy = (row); \
        if (TEST_VALUE(dastat&64)) { \
            if (qlinemode) \
                qrhlineasm4((endx)-lastx[row], (bx>>16)*ysiz+(by>>16)+bufplc, \
                            0L, 0L, by<<16, ylookup[row]+(endx)+frameplace); \
            else \
                rhlineasm4((endx)-lastx[row], (bx>>16)*ysiz+(by>>16)+bufplc, \
                           0L, bx<<16, by<<16, ylookup[row]+(endx)+frameplace); \
        } else { \
            rmhlineasm4((endx)-lastx[row], (bx>>16)*ysiz+(by>>16)+bufplc, \
                        0L, bx<<16, by<<16, ylookup[row]+(endx)+frameplace); \
        } \
    } while (0)

void dorotatesprite(long sx, long sy, long z, short a, short picnum,
                    signed char dashade, char dapalnum, char dastat,
                    long cx1, long cy1, long cx2, long cy2)
{
    long cosang, sinang, v, nextv, dax1, dax2, oy, bx, by, ny1, ny2;
    long i, x, y, x1, y1, x2, y2, gx1, gy1, p, bufplc, palookupoffs;
    long xsiz, ysiz, xoff, yoff, npoints, yplc, yinc, lx, rx, xx, xend;
    long xv, yv, xv2, yv2, obuffermode, qlinemode, y1ve[4], y2ve[4], u4, d4;
    char bad;

    xsiz = tilesizx[picnum]; ysiz = tilesizy[picnum];
    if (TEST_VALUE(dastat&16)) { xoff = 0; yoff = 0; }
    else
    {
        xoff = (long)((signed char)((picanm[picnum]>>8)&255))+(xsiz>>1);
        yoff = (long)((signed char)((picanm[picnum]>>16)&255))+(ysiz>>1);
    }

    if (TEST_VALUE(dastat&4)) yoff = ysiz-yoff;

    cosang = sintable[(a+512)&2047]; sinang = sintable[a&2047];

    /* Convert logical 320 by 200 coordinates to the clip rectangle. */
    if (TEST_VALUE(dastat&2) != 0)
    {
        if (TEST_VALUE(dastat&8) == 0)
        {
            x = xdimenscale;
            sx = ((cx1+cx2+2)<<15)+scale(sx-(320<<15),xdimen,320);
        }
        else
        {
            /* Use the full display width but keep the clip center. */
            x = scale(xdim,yxaspect,320);
            sx = ((cx1+cx2+2)<<15)+scale(sx-(320<<15),xdim,320);
        }
        sy = ((cy1+cy2+2)<<15)+mulscale16(sy-(200<<15),x);
        z = mulscale16(z,x);
    }

    xv = mulscale14(cosang,z);
    yv = mulscale14(sinang,z);
    if ((TEST_VALUE(dastat&2) != 0) || (TEST_VALUE(dastat&8) == 0))
    {
        xv2 = mulscale16(xv,xyaspect);
        yv2 = mulscale16(yv,xyaspect);
    }
    else
    {
        xv2 = xv;
        yv2 = yv;
    }

    ry1[0] = sy - (yv*xoff + xv*yoff);
    ry1[1] = ry1[0] + yv*xsiz;
    ry1[3] = ry1[0] + xv*ysiz;
    ry1[2] = ry1[1]+ry1[3]-ry1[0];
    i = (cy1<<16); if ((ry1[0]<i) && (ry1[1]<i) && (ry1[2]<i) && (ry1[3]<i)) return;
    i = (cy2<<16); if ((ry1[0]>i) && (ry1[1]>i) && (ry1[2]>i) && (ry1[3]>i)) return;

    rx1[0] = sx - (xv2*xoff - yv2*yoff);
    rx1[1] = rx1[0] + xv2*xsiz;
    rx1[3] = rx1[0] - yv2*ysiz;
    rx1[2] = rx1[1]+rx1[3]-rx1[0];
    i = (cx1<<16); if ((rx1[0]<i) && (rx1[1]<i) && (rx1[2]<i) && (rx1[3]<i)) return;
    i = (cx2<<16); if ((rx1[0]>i) && (rx1[1]>i) && (rx1[2]>i) && (rx1[3]>i)) return;

    /* Clipping overwrites the corners. Keep the original texture origin. */
    gx1 = rx1[0]; gy1 = ry1[0];

    if ((npoints = clippoly4(cx1<<16,cy1<<16,(cx2+1)<<16,(cy2+1)<<16)) < 3) return;

    lx = rx1[0]; rx = rx1[0];

    nextv = 0;
    for(v=npoints-1;v>=0;v--)
    {
        x1 = rx1[v]; x2 = rx1[nextv];
        dax1 = (x1>>16); if (x1 < lx) lx = x1;
        dax2 = (x2>>16); if (x1 > rx) rx = x1;
        if (dax1 != dax2)
        {
            y1 = ry1[v]; y2 = ry1[nextv];
            yinc = divscale16(y2-y1,x2-x1);
            if (dax2 > dax1)
            {
                yplc = y1 + mulscale16((dax1<<16)+65535-x1,yinc);
                qinterpolatedown16short((long)(&uplc[dax1]),dax2-dax1,yplc,yinc);
            }
            else
            {
                yplc = y2 + mulscale16((dax2<<16)+65535-x2,yinc);
                qinterpolatedown16short((long)(&dplc[dax2]),dax1-dax2,yplc,yinc);
            }
        }
        nextv = v;
    }

    if (waloff[picnum] == 0) loadtile(picnum);
    setgotpic(picnum);
    bufplc = waloff[picnum];

    /* This build narrows the clamped shade before the palette lookup. */
    dashade = max(min(dashade,numpalookups-1),0);
    palookupoffs = FP_OFF(palookup[dapalnum]) + (dashade<<8);

    i = divscale32(1L,z);
    xv = mulscale14(sinang,i);
    yv = mulscale14(cosang,i);
    if ((TEST_VALUE(dastat&2) != 0) || (TEST_VALUE(dastat&8) == 0))
    {
        yv2 = mulscale16(-xv,yxaspect);
        xv2 = mulscale16(yv,yxaspect);
    }
    else
    {
        yv2 = -xv;
        xv2 = yv;
    }

    x1 = (lx>>16); x2 = (rx>>16);

    oy = 0;
    x = (x1<<16)-1-gx1; y = (oy<<16)+65535-gy1;
    bx = dmulscale16(x,xv2,y,xv);
    by = dmulscale16(x,yv2,y,yv);
    if (TEST_VALUE(dastat&4)) { yv = -yv; yv2 = -yv2; by = (ysiz<<16)-1-by; }

    if (TEST_VALUE(video_backend) == 1)
    {
        if (TEST_VALUE(dastat&128))
        {
            if (origbuffermode == 0)
            {
                obuffermode = buffermode;
                buffermode = 0;
                setactivepage(page);
            }
        }
    }

    if ((chainstat == 0) && (TEST_VALUE(dastat&1) == 0))
    {
        /* The four-column path only accepts tiles up to 256 pixels tall. */
        if ((TEST_VALUE(a&1023) == 0) && (ysiz <= 256))
        {
            if (TEST_VALUE(dastat&64)) setupvlineasm(24L); else setupmvlineasm(24L);
            by <<= 8; yv <<= 8; yv2 <<= 8;

            palookupoffse[0] = palookupoffse[1] = palookupoffse[2] = palookupoffse[3] = palookupoffs;
            vince[0] = vince[1] = vince[2] = vince[3] = yv;

            for(x=x1;x<x2;x+=4)
            {
                bad = 15; xend = min(x2-x,4);
                for(xx=0;xx<xend;xx++)
                {
                    bx += xv2;

                    y1 = uplc[x+xx]; y2 = dplc[x+xx];
                    if (TEST_VALUE(dastat&8) == 0)
                    {
                        if (startumost[x+xx] > y1) y1 = startumost[x+xx];
                        if (startdmost[x+xx] < y2) y2 = startdmost[x+xx];
                    }
                    if (y2 <= y1) continue;

                    by += yv*(y1-oy); oy = y1;

                    bufplce[xx] = (bx>>16)*ysiz+bufplc;
                    vplce[xx] = by;
                    y1ve[xx] = y1;
                    y2ve[xx] = y2-1;
                    bad &= ~pow2char[xx];
                }

                p = x+frameplace;

                /* A nonzero bad mask bypasses the common-height run. */
                u4 = max(max(y1ve[0],y1ve[1]),max(y1ve[2],y1ve[3]));
                d4 = min(min(y2ve[0],y2ve[1]),min(y2ve[2],y2ve[3]));

                if (TEST_VALUE(dastat&64))
                {
                    if ((bad != 0) || (u4 >= d4))
                    {
                        if (!(TEST_VALUE(bad&1)))
                            COLUMN(prevlineasm1, 0, y2ve[0]-y1ve[0], ylookup[y1ve[0]]+p+0);
                        if (!(TEST_VALUE(bad&2)))
                            COLUMN(prevlineasm1, 1, y2ve[1]-y1ve[1], ylookup[y1ve[1]]+p+1);
                        if (!(TEST_VALUE(bad&4)))
                            COLUMN(prevlineasm1, 2, y2ve[2]-y1ve[2], ylookup[y1ve[2]]+p+2);
                        if (!(TEST_VALUE(bad&8)))
                            COLUMN(prevlineasm1, 3, y2ve[3]-y1ve[3], ylookup[y1ve[3]]+p+3);
                        continue;
                    }

                    if (u4 > y1ve[0])
                        vplce[0] = COLUMN(prevlineasm1, 0, u4-y1ve[0]-1, ylookup[y1ve[0]]+p+0);
                    if (u4 > y1ve[1])
                        vplce[1] = COLUMN(prevlineasm1, 1, u4-y1ve[1]-1, ylookup[y1ve[1]]+p+1);
                    if (u4 > y1ve[2])
                        vplce[2] = COLUMN(prevlineasm1, 2, u4-y1ve[2]-1, ylookup[y1ve[2]]+p+2);
                    if (u4 > y1ve[3])
                        vplce[3] = COLUMN(prevlineasm1, 3, u4-y1ve[3]-1, ylookup[y1ve[3]]+p+3);

                    if (d4 >= u4) vlineasm4(d4-u4+1,ylookup[u4]+p);

                    i = p+ylookup[d4+1];
                    if (y2ve[0] > d4)
                        COLUMN(prevlineasm1, 0, y2ve[0]-d4-1, i+0);
                    if (y2ve[1] > d4)
                        COLUMN(prevlineasm1, 1, y2ve[1]-d4-1, i+1);
                    if (y2ve[2] > d4)
                        COLUMN(prevlineasm1, 2, y2ve[2]-d4-1, i+2);
                    if (y2ve[3] > d4)
                        COLUMN(prevlineasm1, 3, y2ve[3]-d4-1, i+3);
                }
                else
                {
                    if ((bad != 0) || (u4 >= d4))
                    {
                        if (!(TEST_VALUE(bad&1)))
                            COLUMN(mvlineasm1, 0, y2ve[0]-y1ve[0], ylookup[y1ve[0]]+p+0);
                        if (!(TEST_VALUE(bad&2)))
                            COLUMN(mvlineasm1, 1, y2ve[1]-y1ve[1], ylookup[y1ve[1]]+p+1);
                        if (!(TEST_VALUE(bad&4)))
                            COLUMN(mvlineasm1, 2, y2ve[2]-y1ve[2], ylookup[y1ve[2]]+p+2);
                        if (!(TEST_VALUE(bad&8)))
                            COLUMN(mvlineasm1, 3, y2ve[3]-y1ve[3], ylookup[y1ve[3]]+p+3);
                        continue;
                    }

                    if (u4 > y1ve[0])
                        vplce[0] = COLUMN(mvlineasm1, 0, u4-y1ve[0]-1, ylookup[y1ve[0]]+p+0);
                    if (u4 > y1ve[1])
                        vplce[1] = COLUMN(mvlineasm1, 1, u4-y1ve[1]-1, ylookup[y1ve[1]]+p+1);
                    if (u4 > y1ve[2])
                        vplce[2] = COLUMN(mvlineasm1, 2, u4-y1ve[2]-1, ylookup[y1ve[2]]+p+2);
                    if (u4 > y1ve[3])
                        vplce[3] = COLUMN(mvlineasm1, 3, u4-y1ve[3]-1, ylookup[y1ve[3]]+p+3);

                    if (d4 >= u4) mvlineasm4(d4-u4+1,ylookup[u4]+p);

                    i = p+ylookup[d4+1];
                    if (y2ve[0] > d4)
                        COLUMN(mvlineasm1, 0, y2ve[0]-d4-1, i+0);
                    if (y2ve[1] > d4)
                        COLUMN(mvlineasm1, 1, y2ve[1]-d4-1, i+1);
                    if (y2ve[2] > d4)
                        COLUMN(mvlineasm1, 2, y2ve[2]-d4-1, i+2);
                    if (y2ve[3] > d4)
                        COLUMN(mvlineasm1, 3, y2ve[3]-d4-1, i+3);
                }

                faketimerhandler();
            }
        }
        else
        {
            if (TEST_VALUE(dastat&64))
            {
                if ((xv2&0x0000ffff) == 0)
                {
                    qlinemode = 1;
                    setupqrhlineasm4(0L,yv2<<16,(xv2>>16)*ysiz+(yv2>>16),palookupoffs,0L,0L);
                }
                else
                {
                    qlinemode = 0;
                    setuprhlineasm4(xv2<<16,yv2<<16,(xv2>>16)*ysiz+(yv2>>16),palookupoffs,ysiz,0L);
                }
            }
            else
                setuprmhlineasm4(xv2<<16,yv2<<16,(xv2>>16)*ysiz+(yv2>>16),palookupoffs,ysiz,0L);

            y1 = uplc[x1];
            if ((TEST_VALUE(dastat&8) == 0) && (startumost[x1] > y1)) y1 = startumost[x1];
            y2 = y1;
            for(x=x1;x<x2;x++)
            {
                ny1 = uplc[x]-1; ny2 = dplc[x];
                if (TEST_VALUE(dastat&8) == 0)
                {
                    if (startumost[x]-1 > ny1) ny1 = startumost[x]-1;
                    if (startdmost[x] < ny2) ny2 = startdmost[x];
                }

                if (ny1 < ny2-1)
                {
                    if (ny1 >= y2)
                    {
                        while (y1 < y2-1)
                        {
                            y1++; if ((y1&31) == 0) faketimerhandler();

                            DRAW_ROW(x, y1);
                        }
                        y1 = ny1;
                    }
                    else
                    {
                        while (y1 < ny1)
                        {
                            y1++; if ((y1&31) == 0) faketimerhandler();

                            DRAW_ROW(x, y1);
                        }
                        while (y1 > ny1) lastx[y1--] = x;
                    }
                    while (y2 > ny2)
                    {
                        y2--; if ((y2&31) == 0) faketimerhandler();

                        DRAW_ROW(x, y2);
                    }
                    while (y2 < ny2) lastx[y2++] = x;
                }
                else
                {
                    while (y1 < y2-1)
                    {
                        y1++; if ((y1&31) == 0) faketimerhandler();

                        DRAW_ROW(x, y1);
                    }
                    if (x == x2-1) { bx += xv2; by += yv2; break; }
                    y1 = uplc[x+1];
                    if ((TEST_VALUE(dastat&8) == 0) && (startumost[x+1] > y1)) y1 = startumost[x+1];
                    y2 = y1;
                }
                bx += xv2; by += yv2;
            }
            while (y1 < y2-1)
            {
                y1++; if ((y1&31) == 0) faketimerhandler();

                DRAW_ROW(x2, y1);
            }
        }
    }
    else
    {
        if (TEST_VALUE(dastat&1) == 0)
        {
            if (TEST_VALUE(dastat&64))
                setupspritevline(palookupoffs,(xv>>16)*ysiz,xv<<16,ysiz,yv,0L);
            else
                msetupspritevline(palookupoffs,(xv>>16)*ysiz,xv<<16,ysiz,yv,0L);
        }
        else
        {
            tsetupspritevline(palookupoffs,(xv>>16)*ysiz,xv<<16,ysiz,yv,0L);
            if (TEST_VALUE(dastat&32)) settransreverse(); else settransnormal();
        }
        for(x=x1;x<x2;x++)
        {
            bx += xv2; by += yv2;

            y1 = uplc[x]; y2 = dplc[x];
            if (TEST_VALUE(dastat&8) == 0)
            {
                if (startumost[x] > y1) y1 = startumost[x];
                if (startdmost[x] < y2) y2 = startdmost[x];
            }
            if (y2 <= y1) continue;

            switch(y1-oy)
            {
                case -1: bx -= xv; by -= yv; oy = y1; break;
                case 0: break;
                case 1: bx += xv; by += yv; oy = y1; break;
                default: bx += xv*(y1-oy); by += yv*(y1-oy); oy = y1; break;
            }

            if (chainstat != 0)
            {
                koutpw(0x3c4,(256<<(x&3))+2);

                if (TEST_VALUE(dastat&1) != 0) koutpw(0x3ce,4+((x&3)<<8));
                p = ylookup[y1]+(x>>2)+chainplace;
            }
            else
            p = ylookup[y1]+x+frameplace;

            if (TEST_VALUE(dastat&1) == 0)
            {
                if (TEST_VALUE(dastat&64))
                    spritevline(0L,by<<16,y2-y1+1,bx<<16,(bx>>16)*ysiz+(by>>16)+bufplc,p);
                else
                    mspritevline(0L,by<<16,y2-y1+1,bx<<16,(bx>>16)*ysiz+(by>>16)+bufplc,p);
            }
            else
            {
                tspritevline(0L,by<<16,y2-y1+1,bx<<16,(bx>>16)*ysiz+(by>>16)+bufplc,p);
                transarea += (y2-y1);
            }
            faketimerhandler();
        }
    }

    if ((TEST_VALUE(video_backend) == 1) && (TEST_VALUE(dastat&128)) && (origbuffermode == 0))
    {
        buffermode = obuffermode;
        setactivepage(page);
    }
}
