// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Hitscan. See docs/BUILD-SOURCE-REFERENCES.md for sources and ABI. */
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


extern sectortype sector[];
extern walltype wall[];
extern spritetype sprite[];
extern short clipsectorlist[], headspritesect[], nextspritesect[];
extern short tilesizx[], tilesizy[], sintable[];
extern long picanm[];
extern unsigned short sqrtable[];

extern int inside(long, long, short);
extern int rintersect(long, long, long, long, long, long, long, long, long, long,
                      long *, long *, long *);
extern void getzsofslope(short, long, long, long *, long *);

/* The bundled compiler tests individual bits directly. Keep the masked
 * values in AX to recover the earlier schedule. A separate pass holds
 * just the wall mask in EAX for the last floor-sprite edge comparison.
 * Both declarations constrain registers without emitting instructions. */
#if defined(HIT_MASKS)
extern short masked(short);
#pragma aux masked = parm [ax] value [ax] modify exact [];
#define PLANE_SLOPE(flags) masked((flags) & 2)
#define WALL_BLOCKS(flags) masked((flags) & 64)
#define hitscan hitscan_masks
#elif defined(HIT_WALL)
extern long blocked(long);
#pragma aux blocked = parm [eax] value [eax] modify exact [];
#define PLANE_SLOPE(flags) ((flags) & 2)
#define WALL_BLOCKS(flags) blocked((flags) & 64)
#define hitscan hitscan_wall_mask
#else
#define PLANE_SLOPE(flags) ((flags) & 2)
#define WALL_BLOCKS(flags) ((flags) & 64)
#endif

/* This Build version normalizes a signed magnitude in even bit steps.
 * The table supplies a root with ten fractional bits. */
extern long nsqrtasm(long);
#pragma aux nsqrtasm = "test eax,eax" "jns pos" "neg eax" "pos: bsr ecx,eax" \
    "cmp cl,11" "jge big" "movzx eax,word ptr sqrtable[eax*2]" "jmp done" \
    "big: sub cl,9" "and cl,0feh" "sar eax,cl" "movzx eax,word ptr sqrtable[eax*2]" \
    "sar cl,1" "shl eax,cl" "done: sar eax,10" \
    parm nomemory [eax] modify exact [eax ecx];

extern long klabs(long);
#pragma aux klabs = "test eax,eax" "jns pos" "neg eax" "pos:" parm nomemory [eax];

extern long scale(long, long, long);
#pragma aux scale = "imul ebx" "idiv ecx" \
    parm nomemory [eax] [ebx] [ecx] modify exact [eax edx];

/* The first argument is the signed sector heinum field. This helper
 * needs its sign extended into EAX before the 64-bit shift. */
extern long divscale15(short, long);
#pragma aux divscale15 = "mov edx,eax" "sar edx,17" "shl eax,15" "idiv ebx" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long divscale30(long, long);
#pragma aux divscale30 = "mov edx,eax" "sar edx,2" "shl eax,30" "idiv ebx" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long mulscale16(long, long);
#pragma aux mulscale16 = "imul ebx" "shrd eax,edx,16" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long mulscale30(long, long);
#pragma aux mulscale30 = "imul ebx" "shrd eax,edx,30" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long dmulscale15(long, long, long, long);
#pragma aux dmulscale15 = "imul ebx" "xchg eax,esi" "mov ebx,edx" "imul edi" \
    "add eax,esi" "adc edx,ebx" "shrd eax,edx,15" \
    parm nomemory [eax] [ebx] [esi] [edi] modify exact [eax ebx edx esi];

extern long dmulscale16(long, long, long, long);
#pragma aux dmulscale16 = "imul ebx" "xchg eax,esi" "mov ebx,edx" "imul edi" \
    "add eax,esi" "adc edx,ebx" "shrd eax,edx,16" \
    parm nomemory [eax] [ebx] [esi] [edi] modify exact [eax ebx edx esi];

int hitscan(long xs, long ys, long zs, short sectnum, long vx, long vy, long vz,
    short *hitsect, short *hitwall, short *hitsprite,
    long *hitx, long *hity, long *hitz)
{
    sectortype *sec;
    walltype *wal, *wal2;
    spritetype *spr;
    long z, zz, x1, y1, z1, x2, y2, z2, x3, y3, x4, y4, intx, inty, intz;
    long topt, topu, bot, dist, offx, offy, cstat;
    long i, j, k, l, tilenum, xoff, yoff, dax, day, daz, daz2;
    long ang, cosang, sinang, xspan, yspan, xrepeat, yrepeat;
    short tempshortcnt, tempshortnum, dasector, startwall, endwall;
    short nextsector;
    char clipyou;

    /* A miss leaves the other indices and Z alone. This version has
     * fixed wall and sprite masks and no cliptype argument. */
    *hitsect = -1;
    if (sectnum < 0) return(-1);

    *hitx = 0x1fffffff; *hity = 0x1fffffff;

    clipsectorlist[0] = sectnum;
    tempshortcnt = 0; tempshortnum = 1;
    do
    {
        dasector = clipsectorlist[tempshortcnt]; sec = &sector[dasector];

        /* Slope denominators use the first edge of the sector.
         * Shift before taking the magnitude, including for odd negatives. */
        x1 = 0x3fffffff;
        if (PLANE_SLOPE(sec->ceilingstat))
        {
            wal = &wall[sec->wallptr]; wal2 = &wall[wal->point2];
            dax = wal2->x-wal->x; day = wal2->y-wal->y;
            i = nsqrtasm(dax*dax+day*day); if (i == 0) continue;
            i = divscale15(sec->ceilingheinum,i);
            dax *= i; day *= i;

            j = (vz<<8)-dmulscale15(dax,vy,-day,vx);
            if (j != 0)
            {
                i = ((sec->ceilingz-zs)<<8)+dmulscale15(dax,ys-wal->y,-day,xs-wal->x);
                if (klabs(i>>1) < klabs(j))
                {
                    i = divscale30(i,j);
                    x1 = xs + mulscale30(vx,i);
                    y1 = ys + mulscale30(vy,i);
                    z1 = zs + mulscale30(vz,i);
                }
            }
        }
        else if ((vz < 0) && (zs >= sec->ceilingz))
        {
            z1 = sec->ceilingz; i = z1-zs;
            if (klabs(i>>1) < -vz)
            {
                i = divscale30(i,vz);
                x1 = xs + mulscale30(vx,i);
                y1 = ys + mulscale30(vy,i);
            }
        }
        if (klabs(x1-xs)+klabs(y1-ys) < klabs((*hitx)-xs)+klabs((*hity)-ys))
            if (inside(x1,y1,dasector) != 0)
            {
                *hitsect = dasector; *hitwall = -1; *hitsprite = -1;
                *hitx = x1; *hity = y1; *hitz = z1;
            }

        x1 = 0x3fffffff;
        if (PLANE_SLOPE(sec->floorstat))
        {
            wal = &wall[sec->wallptr]; wal2 = &wall[wal->point2];
            dax = wal2->x-wal->x; day = wal2->y-wal->y;
            i = nsqrtasm(dax*dax+day*day); if (i == 0) continue;
            i = divscale15(sec->floorheinum,i);
            dax *= i; day *= i;

            j = (vz<<8)-dmulscale15(dax,vy,-day,vx);
            if (j != 0)
            {
                i = ((sec->floorz-zs)<<8)+dmulscale15(dax,ys-wal->y,-day,xs-wal->x);
                if (klabs(i>>1) < klabs(j))
                {
                    i = divscale30(i,j);
                    x1 = xs + mulscale30(vx,i);
                    y1 = ys + mulscale30(vy,i);
                    z1 = zs + mulscale30(vz,i);
                }
            }
        }
        else if ((vz > 0) && (zs <= sec->floorz))
        {
            z1 = sec->floorz; i = z1-zs;
            if (klabs(i>>1) < vz)
            {
                i = divscale30(i,vz);
                x1 = xs + mulscale30(vx,i);
                y1 = ys + mulscale30(vy,i);
            }
        }
        if (klabs(x1-xs)+klabs(y1-ys) < klabs((*hitx)-xs)+klabs((*hity)-ys))
            if (inside(x1,y1,dasector) != 0)
            {
                *hitsect = dasector; *hitwall = -1; *hitsprite = -1;
                *hitx = x1; *hity = y1; *hitz = z1;
            }

        /* Walk through open portals, appending each sector only once. */
        startwall = sec->wallptr; endwall = startwall + sec->wallnum;
        for(z=startwall,wal=&wall[startwall];z<endwall;z++,wal++)
        {
            wal2 = &wall[wal->point2];
            x1 = wal->x; y1 = wal->y; x2 = wal2->x; y2 = wal2->y;

            if ((x1-xs)*(y2-ys) < (x2-xs)*(y1-ys)) continue;
            if (rintersect(xs,ys,zs,vx,vy,vz,x1,y1,x2,y2,&intx,&inty,&intz) == 0) continue;

            if (klabs(intx-xs)+klabs(inty-ys) >= klabs((*hitx)-xs)+klabs((*hity)-ys)) continue;

            nextsector = wal->nextsector;
            if ((nextsector < 0) || WALL_BLOCKS(wal->cstat))
            {
                *hitsect = dasector; *hitwall = z; *hitsprite = -1;
                *hitx = intx; *hity = inty; *hitz = intz;
                continue;
            }
            getzsofslope(nextsector,intx,inty,&daz,&daz2);
            if ((intz <= daz) || (intz >= daz2))
            {
                *hitsect = dasector; *hitwall = z; *hitsprite = -1;
                *hitx = intx; *hity = inty; *hitz = intz;
                continue;
            }

            for(zz=tempshortnum-1;zz>=0;zz--)
                if (clipsectorlist[zz] == nextsector) break;
            if (zz < 0) clipsectorlist[tempshortnum++] = nextsector;
        }

        for(z=headspritesect[dasector];z>=0;z=nextspritesect[z])
        {
            spr = &sprite[z];
            cstat = spr->cstat;
            if ((cstat&256) == 0) continue;

            x1 = spr->x; y1 = spr->y; z1 = spr->z;
            switch(cstat&48)
            {
                case 0:  /* Camera-facing sprite */
                    topt = vx*(x1-xs) + vy*(y1-ys); if (topt <= 0) continue;
                    bot = vx*vx + vy*vy; if (bot == 0) continue;

                    intz = zs+scale(vz,topt,bot);

                    i = (tilesizy[spr->picnum]*spr->yrepeat<<2);
                    if (cstat&128) z1 += (i>>1);
                    if (picanm[spr->picnum]&0x00ff0000)
                        z1 -= ((long)((signed char)((picanm[spr->picnum]>>16)&255))*spr->yrepeat<<2);
                    if ((intz > z1) || (intz < z1-i)) continue;
                    topu = vx*(y1-ys) - vy*(x1-xs);

                    offx = scale(vx,topu,bot);
                    offy = scale(vy,topu,bot);
                    dist = offx*offx + offy*offy;
                    i = tilesizx[spr->picnum]*spr->xrepeat; i *= i;
                    if (dist > (i>>7)) continue;
                    intx = xs + scale(vx,topt,bot);
                    inty = ys + scale(vy,topt,bot);

                    if (klabs(intx-xs)+klabs(inty-ys) > klabs((*hitx)-xs)+klabs((*hity)-ys))
                        continue;

                    *hitsect = dasector; *hitwall = -1; *hitsprite = z;
                    *hitx = intx; *hity = inty; *hitz = intz;
                    break;
                case 16:  /* Wall sprite endpoints, relative to the center */
                    tilenum = spr->picnum;
                    xoff = (long)((signed char)((picanm[tilenum]>>8)&255))+((long)spr->xoffset);
                    if ((cstat&4) > 0) xoff = -xoff;
                    k = spr->ang; l = spr->xrepeat;
                    dax = sintable[k&2047]*l; day = sintable[(k+1536)&2047]*l;
                    l = tilesizx[tilenum]; k = (l>>1)+xoff;
                    x1 -= mulscale16(dax,k); x2 = x1+mulscale16(dax,l);
                    y1 -= mulscale16(day,k); y2 = y1+mulscale16(day,l);

                    if ((cstat&64) != 0)  /* Cull the back of a one-sided sprite. */
                        if ((x1-xs)*(y2-ys) < (x2-xs)*(y1-ys)) continue;

                    if (rintersect(xs,ys,zs,vx,vy,vz,x1,y1,x2,y2,&intx,&inty,&intz) == 0) continue;

                    if (klabs(intx-xs)+klabs(inty-ys) > klabs((*hitx)-xs)+klabs((*hity)-ys))
                        continue;

                    k = ((tilesizy[spr->picnum]*spr->yrepeat)<<2);
                    if (cstat&128) daz = spr->z+(k>>1); else daz = spr->z;
                    if (picanm[spr->picnum]&0x00ff0000)
                        daz -= ((long)((signed char)((picanm[spr->picnum]>>16)&255))*spr->yrepeat<<2);
                    if ((intz < daz) && (intz > daz-k))
                    {
                        *hitsect = dasector; *hitwall = -1; *hitsprite = z;
                        *hitx = intx; *hity = inty; *hitz = intz;
                    }
                    break;
                case 32:  /* Ray crossing the floor sprite quad */
                    if (vz == 0) continue;
                    intz = z1;
                    if (((intz-zs)^vz) < 0) continue;
                    if ((cstat&64) != 0)
                        if ((zs > intz) == ((cstat&8)==0)) continue;

                    intx = xs+scale(intz-zs,vx,vz);
                    inty = ys+scale(intz-zs,vy,vz);

                    if (klabs(intx-xs)+klabs(inty-ys) > klabs((*hitx)-xs)+klabs((*hity)-ys))
                        continue;

                    tilenum = spr->picnum;
                    xoff = (long)((signed char)((picanm[tilenum]>>8)&255))+((long)spr->xoffset);
                    yoff = (long)((signed char)((picanm[tilenum]>>16)&255))+((long)spr->yoffset);
                    if ((cstat&4) > 0) xoff = -xoff;
                    if ((cstat&8) > 0) yoff = -yoff;

                    ang = spr->ang;
                    cosang = sintable[(ang+512)&2047]; sinang = sintable[ang];
                    xspan = tilesizx[tilenum]; xrepeat = spr->xrepeat;
                    yspan = tilesizy[tilenum]; yrepeat = spr->yrepeat;

                    dax = ((xspan>>1)+xoff)*xrepeat; day = ((yspan>>1)+yoff)*yrepeat;
                    x1 += dmulscale16(sinang,dax,cosang,day)-intx;
                    y1 += dmulscale16(sinang,day,-cosang,dax)-inty;
                    l = xspan*xrepeat;
                    x2 = x1 - mulscale16(sinang,l);
                    y2 = y1 + mulscale16(cosang,l);
                    l = yspan*yrepeat;
                    k = -mulscale16(cosang,l); x3 = x2+k; x4 = x1+k;
                    k = -mulscale16(sinang,l); y3 = y2+k; y4 = y1+k;

                    clipyou = 0;
                    if ((y1^y2) < 0)
                    {
                        if ((x1^x2) < 0) clipyou ^= (x1*y2<x2*y1)^(y1<y2);
                        else if (x1 >= 0) clipyou ^= 1;
                    }
                    if ((y2^y3) < 0)
                    {
                        if ((x2^x3) < 0) clipyou ^= (x2*y3<x3*y2)^(y2<y3);
                        else if (x2 >= 0) clipyou ^= 1;
                    }
                    if ((y3^y4) < 0)
                    {
                        if ((x3^x4) < 0) clipyou ^= (x3*y4<x4*y3)^(y3<y4);
                        else if (x3 >= 0) clipyou ^= 1;
                    }
                    if ((y4^y1) < 0)
                    {
                        if ((x4^x1) < 0) clipyou ^= (x4*y1<x1*y4)^(y4<y1);
                        else if (x4 >= 0) clipyou ^= 1;
                    }

                    if (clipyou != 0)
                    {
                        *hitsect = dasector; *hitwall = -1; *hitsprite = z;
                        *hitx = intx; *hity = inty; *hitz = intz;
                    }
                    break;
            }
        }
        tempshortcnt++;
    } while (tempshortcnt < tempshortnum);
    return(0);
}
