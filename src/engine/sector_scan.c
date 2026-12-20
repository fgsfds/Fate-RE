// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Scan visible sectors, project their walls and group columns into bunches.
 * See docs/BUILD-SOURCE-REFERENCES.md for source and version notes. */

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

typedef struct
{
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    char pal, clipdist, filler;
    unsigned char xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum;
    short ang, owner, xvel, yvel, zvel;
    short lotag, hitag, extra;
} spritetype;

#pragma pack()
#define MAXSPRITESONSCREEN 1024

extern sectortype sector[];
extern walltype wall[];
extern spritetype sprite[], tsprite[];
extern char automapping, showinvisibility, show2dsector[], gotsector[], pow2char[];
extern short headspritesect[], nextspritesect[], scan_sector_stack[], scan_sector_depth;
extern long spritesortcnt, globalposx, globalposy, cosglobalang, singlobalang;
extern long halfxdimen, xdimen, xb1[], xb2[], scan_left_depth[], scan_right_depth[], rx1[], rx2[], ry1[], ry2[];
extern short room_bunch_count, room_scan_count, scan_sector[], thewall[], p2[], bunchfirst[], bunchlast[];

extern void copybufbyte(const void *, void *, long);
#pragma aux copybufbyte = \
    "test cl,1" "jz skipbyte" "movsb" \
    "skipbyte: shr ecx,2" "jnc skipword" "movsw" \
    "skipword: rep movsd" \
    parm [esi][edi][ecx] modify exact [esi edi ecx];

extern long mulscale5(long, long);
#pragma aux mulscale5 = \
    "imul ebx" \
    "shrd eax, edx, 5" \
    parm nomemory [eax][ebx] \
    modify exact [eax edx];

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

extern long scale(long, long, long);
#pragma aux scale = \
    "imul ebx" \
    "idiv ecx" \
    parm nomemory [eax][ebx][ecx] \
    modify exact [eax edx];

/* Both exits reuse the end of drawrooms, which releases the 56-byte
 * local frame before restoring the six saved registers. */
extern void finish_scansector(void);
#pragma aux finish_scansector aborts modify exact [];

void scansector(short sectnum)
{
    walltype *wal, *wal2;
    spritetype *spr;
    long xs, ys, x1, y1, x2, y2, xp1, yp1, xp2, yp2, templong;
    short z, zz, startwall, endwall, numscansbefore, scanfirst, bunchfrst;
    short nextsectnum;

    if (sectnum < 0) goto done;

    if (automapping) show2dsector[sectnum>>3] |= pow2char[sectnum&7];

    scan_sector_stack[0] = sectnum, scan_sector_depth = 1;
    do
    {
        sectnum = scan_sector_stack[--scan_sector_depth];

        for (z=headspritesect[sectnum];z>=0;z=nextspritesect[z])
        {
            spr = &sprite[z];
            if ((((spr->cstat&0x8000) == 0) || (showinvisibility)) &&
                  (spr->xrepeat > 0) && (spr->yrepeat > 0) &&
                  (spritesortcnt < MAXSPRITESONSCREEN))
            {
                xs = spr->x-globalposx; ys = spr->y-globalposy;
                if ((spr->cstat&48) || (xs*cosglobalang+ys*singlobalang > 0))
                {
                    copybufbyte(spr,&tsprite[spritesortcnt],sizeof(spritetype));
                    tsprite[spritesortcnt++].owner = z;
                }
            }
        }

        gotsector[sectnum>>3] |= pow2char[sectnum&7];

        bunchfrst = room_bunch_count;
        numscansbefore = room_scan_count;

        startwall = sector[sectnum].wallptr;
        endwall = startwall + sector[sectnum].wallnum;
        scanfirst = room_scan_count;
        for (z=startwall,wal=&wall[z];z<endwall;z++,wal++)
        {
            nextsectnum = wal->nextsector;

            wal2 = &wall[wal->point2];
            x1 = wal->x-globalposx; y1 = wal->y-globalposy;
            x2 = wal2->x-globalposx; y2 = wal2->y-globalposy;

            if ((nextsectnum >= 0) && ((wal->cstat&32) == 0))
                if ((gotsector[nextsectnum>>3]&pow2char[nextsectnum&7]) == 0)
                {
                    templong = x1*y2-x2*y1;
                    if (((unsigned)templong+262144) < 524288)
                        if (mulscale5(templong,templong) <= (x2-x1)*(x2-x1)+(y2-y1)*(y2-y1))
                            scan_sector_stack[scan_sector_depth++] = nextsectnum;
                }

            if ((z == startwall) || (wall[z-1].point2 != z))
            {
                xp1 = dmulscale6(y1,cosglobalang,-x1,singlobalang);
                yp1 = dmulscale6(x1,cosglobalang,y1,singlobalang);
            }
            else
            {
                xp1 = xp2;
                yp1 = yp2;
            }
            xp2 = dmulscale6(y2,cosglobalang,-x2,singlobalang);
            yp2 = dmulscale6(x2,cosglobalang,y2,singlobalang);
            if ((yp1 < 256) && (yp2 < 256)) goto skipitaddwall;

            // Reject the back side of the wall.
            if (dmulscale32(xp1,yp2,-xp2,yp1) >= 0) goto skipitaddwall;

            if (xp1 >= -yp1)
            {
                if ((xp1 > yp1) || (yp1 == 0)) goto skipitaddwall;
                xb1[room_scan_count] = halfxdimen + scale(xp1,halfxdimen,yp1);
                if (xp1 >= 0) xb1[room_scan_count]++;   //Fix for SIGNED divide
                if (xb1[room_scan_count] >= xdimen) xb1[room_scan_count] = xdimen-1;
                scan_left_depth[room_scan_count] = yp1;
            }
            else
            {
                if (xp2 < -yp2) goto skipitaddwall;
                xb1[room_scan_count] = 0;
                templong = yp1-yp2+xp1-xp2;
                if (templong == 0) goto skipitaddwall;
                scan_left_depth[room_scan_count] = yp1 + scale(yp2-yp1,xp1+yp1,templong);
            }
            if (scan_left_depth[room_scan_count] < 256) goto skipitaddwall;

            if (xp2 <= yp2)
            {
                if ((xp2 < -yp2) || (yp2 == 0)) goto skipitaddwall;
                xb2[room_scan_count] = halfxdimen + scale(xp2,halfxdimen,yp2) - 1;
                if (xp2 >= 0) xb2[room_scan_count]++;   //Fix for SIGNED divide
                if (xb2[room_scan_count] >= xdimen) xb2[room_scan_count] = xdimen-1;
                scan_right_depth[room_scan_count] = yp2;
            }
            else
            {
                if (xp1 > yp1) goto skipitaddwall;
                xb2[room_scan_count] = xdimen-1;
                templong = xp2-xp1+yp1-yp2;
                if (templong == 0) goto skipitaddwall;
                scan_right_depth[room_scan_count] = yp1 + scale(yp2-yp1,yp1-xp1,templong);
            }
            if ((scan_right_depth[room_scan_count] < 256) ||
                (xb1[room_scan_count] > xb2[room_scan_count])) goto skipitaddwall;

            // Record a visible scan.
            scan_sector[room_scan_count] = sectnum; thewall[room_scan_count] = z;
            rx1[room_scan_count] = xp1; ry1[room_scan_count] = yp1;
            rx2[room_scan_count] = xp2; ry2[room_scan_count] = yp2;
            p2[room_scan_count] = room_scan_count+1;
            room_scan_count++;
skipitaddwall:

            if ((wall[z].point2 < z) && (scanfirst < room_scan_count))
                p2[room_scan_count-1] = scanfirst, scanfirst = room_scan_count;
        }

        for (z=numscansbefore;z<room_scan_count;z++)
            if ((wall[thewall[z]].point2 != thewall[p2[z]]) || (xb2[z] >= xb1[p2[z]]))
                bunchfirst[room_bunch_count++] = p2[z], p2[z] = -1;

        for (z=bunchfrst;z<room_bunch_count;z++)
        {
            zz = bunchfirst[z]; while (p2[zz] >= 0) zz = p2[zz];
            bunchlast[z] = zz;
        }
    } while (scan_sector_depth > 0);
done:
    finish_scansector();
}
