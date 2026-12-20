// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Flat and sloped sector edges share the same projection and clipping
 * conventions. This revision uses the unscaled view rays at the sides. */
#pragma pack(1)
typedef struct
{
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat;
    short ceilingpicnum, ceilingheinum;
    signed char ceilingshade;
    char ceilingpal, ceilingxpanning, ceilingypanning;
    short floorpicnum, floorheinum;
    signed char floorshade;
    char floorpal, floorxpanning, floorypanning;
    char visibility, filler;
    short lotag, hitag, extra;
} sectortype;

typedef struct
{
    long x, y;
    short point2, nextwall, nextsector, cstat;
    short picnum, overpicnum;
    signed char shade;
    char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} walltype;
#pragma pack()

/* Preserve 32-bit wraparound for negative coordinates and long rays. */
#define shl32(v,n) ((long)((unsigned long)(v) << (n)))
#define mul32(a,b) ((long)((unsigned long)(a) * (b)))
#define cross32(ax,ay,bx,by) ((long)((unsigned long)(ax) * (by) - (unsigned long)(ay) * (bx)))
#define max(a,b) (((a) > (b)) ? (a) : (b))

extern sectortype sector[];
extern walltype wall[];
extern long camera_x, camera_y, camera_z, view_ray_y, view_ray_x;
extern long xb1[], xb2[], scan_left_depth[], scan_right_depth[], globalhoriz, xdimen, ydimen;
extern long xdimenscale, wall_clip_top, wall_clip_bottom, fpuasm;
extern unsigned short sqrtable[];
extern short scan_wall_index[];
#define globaluclip wall_clip_top
#define globaldclip wall_clip_bottom

extern long scale(long, long, long);
#pragma aux scale = \
    "imul ebx" \
    "idiv ecx" \
    parm nomemory [eax][ebx][ecx] \
    modify exact [eax edx];

extern long mulscale20(long, long);
#pragma aux mulscale20 = \
    "imul ebx" \
    "shrd eax, edx, 20" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long mulscale30(long, long);
#pragma aux mulscale30 = \
    "imul ebx" \
    "shrd eax, edx, 30" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long dmulscale24(long, long, long, long);
#pragma aux dmulscale24 = \
    "imul ebx" \
    "xchg esi, eax" \
    "mov ebx, edx" \
    "imul edi" \
    "add eax, esi" \
    "adc edx, ebx" \
    "shrd eax, edx, 24" \
    parm nomemory [eax][ebx][esi][edi] \
    modify exact [eax ebx edx esi];

/* Keep the historical default promotions here. With a long prototype,
 * Watcom 10.0a combines the signed height load and extension. */
extern long divscale15();
#pragma aux divscale15 = \
    "mov edx, eax" \
    "sar edx, 17" \
    "shl eax, 15" \
    "idiv ebx" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

extern long divscale28(long, long);
#pragma aux divscale28 = \
    "mov edx, eax" \
    "sar edx, 4" \
    "shl eax, 28" \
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

extern long klabs(long);
#pragma aux klabs = \
    "test eax, eax" \
    "jns skipnegate" \
    "neg eax" \
    "skipnegate:" \
    parm nomemory [eax];

extern void clearbufbyte(void *, long, long);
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

extern void qinterpolatedown16short(void *, long, long, long);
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

long owallmost(short *mostbuf, long w, long z)
{
    long bad, inty, xcross, y, yinc;
    long s1, s2, s3, s4, ix1, ix2, iy1, iy2, t;

    z = shl32(z, 7);
    s1 = mulscale20(globaluclip, scan_left_depth[w]);
    s2 = mulscale20(globaluclip, scan_right_depth[w]);
    s3 = mulscale20(globaldclip, scan_left_depth[w]);
    s4 = mulscale20(globaldclip, scan_right_depth[w]);
    /* Low bits flag top clipping, high bits flag bottom clipping. */
    bad = (z<s1)+((z<s2)<<1)+((z>s3)<<2)+((z>s4)<<3);

    ix1 = xb1[w]; iy1 = scan_left_depth[w];
    ix2 = xb2[w]; iy2 = scan_right_depth[w];

    if ((bad&3) == 3)
    {
        clearbufbyte(&mostbuf[ix1], (ix2-ix1+1)*sizeof(mostbuf[0]), 0L);
        return bad;
    }

    if ((bad&12) == 12)
    {
        clearbufbyte(&mostbuf[ix1], (ix2-ix1+1)*sizeof(mostbuf[0]), ydimen+(ydimen<<16));
        return bad;
    }

    if (bad&3)
    {
        t = divscale30(z-s1, s2-s1);
        inty = scan_left_depth[w] + mulscale30(scan_right_depth[w]-scan_left_depth[w], t);
        xcross = xb1[w] + scale(mulscale30(scan_right_depth[w], t), xb2[w]-xb1[w], inty);

        if ((bad&3) == 2)
        {
            if (xb1[w] <= xcross) { iy2 = inty; ix2 = xcross; }
            clearbufbyte(&mostbuf[xcross+1], (xb2[w]-xcross)*sizeof(mostbuf[0]), 0L);
        }
        else
        {
            if (xcross <= xb2[w]) { iy1 = inty; ix1 = xcross; }
            clearbufbyte(&mostbuf[xb1[w]], (xcross-xb1[w]+1)*sizeof(mostbuf[0]), 0L);
        }
    }

    if (bad&12)
    {
        t = divscale30(z-s3, s4-s3);
        inty = scan_left_depth[w] + mulscale30(scan_right_depth[w]-scan_left_depth[w], t);
        xcross = xb1[w] + scale(mulscale30(scan_right_depth[w], t), xb2[w]-xb1[w], inty);

        if ((bad&12) == 8)
        {
            if (xb1[w] <= xcross) { iy2 = inty; ix2 = xcross; }
            clearbufbyte(&mostbuf[xcross+1], (xb2[w]-xcross)*sizeof(mostbuf[0]), ydimen+(ydimen<<16));
        }
        else
        {
            if (xcross <= xb2[w]) { iy1 = inty; ix1 = xcross; }
            clearbufbyte(&mostbuf[xb1[w]], (xcross-xb1[w]+1)*sizeof(mostbuf[0]), ydimen+(ydimen<<16));
        }
    }

    /* The interpolation spans both endpoints and clamps the outer samples. */
    y = shl32(scale(z, xdimenscale, iy1), 4);
    yinc = (shl32(scale(z, xdimenscale, iy2), 4)-y) / (ix2-ix1+1);
    qinterpolatedown16short(&mostbuf[ix1], ix2-ix1+1, y+shl32(globalhoriz, 16), yinc);

    if (mostbuf[ix1] < 0) mostbuf[ix1] = 0;
    if (mostbuf[ix1] > ydimen) mostbuf[ix1] = ydimen;
    if (mostbuf[ix2] < 0) mostbuf[ix2] = 0;
    if (mostbuf[ix2] > ydimen) mostbuf[ix2] = ydimen;

    return bad;
}

long wallmost(short *mostbuf, long w, long sectnum, char dastat)
{
    long bad, i, j, t, y, z, inty, intz, xcross, yinc, fw;
    long x1, y1, z1, x2, y2, z2, xv, yv, dx, dy, dasqr, oz1, oz2;
    long s1, s2, s3, s4, ix1, ix2, iy1, iy2;

    /* Test the short flag before promotion. The flat path shares one call. */
    if (dastat == 0)
    {
        z = sector[sectnum].ceilingz-camera_z;
        if ((int)(short)(sector[sectnum].ceilingstat&2) == 0) return owallmost(mostbuf, w, z);
    }
    else
    {
        z = sector[sectnum].floorz-camera_z;
        if ((int)(short)(sector[sectnum].floorstat&2) == 0) return owallmost(mostbuf, w, z);
    }

    i = scan_wall_index[w];

    x1 = wall[i].x; x2 = wall[wall[i].point2].x-x1;
    y1 = wall[i].y; y2 = wall[wall[i].point2].y-y1;

    fw = sector[sectnum].wallptr; i = wall[fw].point2;
    dx = wall[i].x-wall[fw].x; dy = wall[i].y-wall[fw].y;
    /* The original max macro evaluates the larger operand twice. */
    dasqr = max(nsqrtasm((long)((unsigned long)dx*dx+(unsigned long)dy*dy)), 16);

    /* At the edges use the screen ray instead of the unclipped endpoint. */
    if (xb1[w] == 0)
        { xv = view_ray_x+view_ray_y; yv = view_ray_y-view_ray_x; }
    else
        { xv = x1-camera_x; yv = y1-camera_y; }
    i = cross32(xv, yv, x1-camera_x, y1-camera_y);
    j = cross32(x2, y2, xv, yv);
    if (klabs(j) > klabs(i>>3)) i = divscale28(i, j);
    if (dastat == 0)
    {
        t = divscale15(sector[sectnum].ceilingheinum, dasqr);
        z1 = sector[sectnum].ceilingz;
    }
    else
    {
        t = divscale15(sector[sectnum].floorheinum, dasqr);
        z1 = sector[sectnum].floorz;
    }
    z1 = dmulscale24(mul32(dx, t), mulscale20(y2, i) + shl32(y1-wall[fw].y, 8),
                     mul32(0UL-dy, t), mulscale20(x2, i) + shl32(x1-wall[fw].x, 8))
       + shl32(z1-camera_z, 7);

    if (xb2[w] == xdimen-1)
        { xv = view_ray_x-view_ray_y; yv = view_ray_y+view_ray_x; }
    else
        { xv = (x2+x1)-camera_x; yv = (y2+y1)-camera_y; }
    i = cross32(xv, yv, x1-camera_x, y1-camera_y);
    j = cross32(x2, y2, xv, yv);
    if (klabs(j) > klabs(i>>3)) i = divscale28(i, j);
    if (dastat == 0)
    {
        t = divscale15(sector[sectnum].ceilingheinum, dasqr);
        z2 = sector[sectnum].ceilingz;
    }
    else
    {
        t = divscale15(sector[sectnum].floorheinum, dasqr);
        z2 = sector[sectnum].floorz;
    }
    z2 = dmulscale24(mul32(dx, t), mulscale20(y2, i) + shl32(y1-wall[fw].y, 8),
                     mul32(0UL-dy, t), mulscale20(x2, i) + shl32(x1-wall[fw].x, 8))
       + shl32(z2-camera_z, 7);

    s1 = mulscale20(globaluclip, scan_left_depth[w]);
    s2 = mulscale20(globaluclip, scan_right_depth[w]);
    s3 = mulscale20(globaldclip, scan_left_depth[w]);
    s4 = mulscale20(globaldclip, scan_right_depth[w]);
    bad = (z1<s1)+((z2<s2)<<1)+((z1>s3)<<2)+((z2>s4)<<3);

    ix1 = xb1[w]; ix2 = xb2[w];
    iy1 = scan_left_depth[w]; iy2 = scan_right_depth[w];
    /* Both intersections use the two original heights. */
    oz1 = z1; oz2 = z2;

    if ((bad&3) == 3)
    {
        clearbufbyte(&mostbuf[ix1], (ix2-ix1+1)*sizeof(mostbuf[0]), 0L);
        return bad;
    }

    if ((bad&12) == 12)
    {
        clearbufbyte(&mostbuf[ix1], (ix2-ix1+1)*sizeof(mostbuf[0]), ydimen+(ydimen<<16));
        return bad;
    }

    if (bad&3)
    {
        t = divscale30(oz1-s1, s2-s1+oz1-oz2);
        inty = scan_left_depth[w] + mulscale30(scan_right_depth[w]-scan_left_depth[w], t);
        intz = oz1 + mulscale30(oz2-oz1, t);
        xcross = xb1[w] + scale(mulscale30(scan_right_depth[w], t), xb2[w]-xb1[w], inty);

        if ((bad&3) == 2)
        {
            if (xb1[w] <= xcross) { z2 = intz; iy2 = inty; ix2 = xcross; }
            clearbufbyte(&mostbuf[xcross+1], (xb2[w]-xcross)*sizeof(mostbuf[0]), 0L);
        }
        else
        {
            if (xcross <= xb2[w]) { z1 = intz; iy1 = inty; ix1 = xcross; }
            clearbufbyte(&mostbuf[xb1[w]], (xcross-xb1[w]+1)*sizeof(mostbuf[0]), 0L);
        }
    }

    if (bad&12)
    {
        t = divscale30(oz1-s3, s4-s3+oz1-oz2);
        inty = scan_left_depth[w] + mulscale30(scan_right_depth[w]-scan_left_depth[w], t);
        intz = oz1 + mulscale30(oz2-oz1, t);
        xcross = xb1[w] + scale(mulscale30(scan_right_depth[w], t), xb2[w]-xb1[w], inty);

        if ((bad&12) == 8)
        {
            if (xb1[w] <= xcross) { z2 = intz; iy2 = inty; ix2 = xcross; }
            clearbufbyte(&mostbuf[xcross+1], (xb2[w]-xcross)*sizeof(mostbuf[0]), ydimen+(ydimen<<16));
        }
        else
        {
            if (xcross <= xb2[w]) { z1 = intz; iy1 = inty; ix1 = xcross; }
            clearbufbyte(&mostbuf[xb1[w]], (xcross-xb1[w]+1)*sizeof(mostbuf[0]), ydimen+(ydimen<<16));
        }
    }

    /* The interpolation spans both endpoints and clamps the outer samples. */
    y = shl32(scale(z1, xdimenscale, iy1), 4);
    yinc = (shl32(scale(z2, xdimenscale, iy2), 4)-y) / (ix2-ix1+1);
    qinterpolatedown16short(&mostbuf[ix1], ix2-ix1+1, y+shl32(globalhoriz, 16), yinc);

    if (mostbuf[ix1] < 0) mostbuf[ix1] = 0;
    if (mostbuf[ix1] > ydimen) mostbuf[ix1] = ydimen;
    if (mostbuf[ix2] < 0) mostbuf[ix2] = 0;
    if (mostbuf[ix2] > ydimen) mostbuf[ix2] = ydimen;

    return bad;
}
