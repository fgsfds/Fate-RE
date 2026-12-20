// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Move a point while sliding along clip lines. See docs/BUILD-SOURCE-REFERENCES.md. */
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

extern short clipsectnum, editstatus;
extern short clipnum;
extern long rxi[], ryi[];
extern unsigned short sqrtable[];
extern long getflorzofslope(short, long, long);
extern long getceilzofslope(short, long, long);
extern void addclipline(long, long, long, long, long);
extern int rintersect(long, long, long, long, long, long, long, long, long, long,
                      long *, long *, long *);
extern long clipinsideboxline(long, long, long, long, long, long, long);
#define MAXCLIPDIST 1024

extern long nsqrtasm(long);
#pragma aux nsqrtasm = "test eax,eax" "jns pos" "neg eax" "pos: bsr ecx,eax" \
    "cmp cl,11" "jge big" "movzx eax,word ptr sqrtable[eax*2]" "jmp done" \
    "big: sub cl,9" "and cl,0feh" "sar eax,cl" "movzx eax,word ptr sqrtable[eax*2]" \
    "sar cl,1" "shl eax,cl" "done: sar eax,10" \
    parm nomemory [eax] modify exact [eax ecx];

/* The sine table supplies a signed word, extended at the call site. */
extern long mulscale14(short, long);
#pragma aux mulscale14 = "imul ebx" "shrd eax,edx,14" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long mulscale16(long, long);
#pragma aux mulscale16 = "imul ebx" "shrd eax,edx,16" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long dmulscale16(long, long, long, long);
#pragma aux dmulscale16 = "imul ebx" "xchg eax,esi" "mov ebx,edx" "imul edi" \
    "add eax,esi" "adc edx,ebx" "shrd eax,edx,16" \
    parm nomemory [eax] [ebx] [esi] [edi] modify exact [eax ebx edx esi];

extern short numsectors, clipobjectval[], hitwalls[];
extern long clipx1[], clipy1[], clipx2[], clipy2[];
extern int inside(long, long, short);
extern long raytrace(long, long, long *, long *);
extern void keepaway(long *, long *, short);
extern void getcliplines(long, long, long, long, long, short, long, long, long, char);

extern long divscale20(long, long);
#pragma aux divscale20 = "mov edx,eax" "sar edx,12" "shl eax,20" "idiv ebx" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long mulscale20(long, long);
#pragma aux mulscale20 = "imul ebx" "shrd eax,edx,20" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

#define BOX_TRACES 3
long clipmove(long *x, long *y, long *z, short *sectnum,
              long xvect, long yvect, long walldist,
              long ceildist, long flordist, char cliptype)
{
    long i, j, templong1, templong2;
    long oxvect, oyvect, goalx, goaly, intx, inty, lx, ly, retval;
    short hitwall, cnt;

    if ((xvect|yvect) == 0) return(0);
    retval = 0;

    oxvect = xvect;
    oyvect = yvect;

    goalx = (*x) + (xvect>>14);
    goaly = (*y) + (yvect>>14);
    getcliplines(*x, *y, *z, goalx, goaly, *sectnum,
                 walldist, ceildist, flordist, cliptype);

    /* Allow up to three traces, reporting the first wall or sprite hit. */
    hitwall = 0;
    cnt = BOX_TRACES;
    do
    {
        intx = goalx; inty = goaly;
        if ((hitwall = raytrace(*x, *y, &intx, &inty)) >= 0)
        {
            lx = clipx2[hitwall]-clipx1[hitwall];
            ly = clipy2[hitwall]-clipy1[hitwall];
            /* Project the remaining displacement onto the collision line. */
            templong2 = lx*lx + ly*ly;
            if (templong2 > 0)
            {
                templong1 = (goalx-intx)*lx + (goaly-inty)*ly;

                i = divscale20(templong1,templong2);
                goalx = mulscale20(lx,i)+intx;
                goaly = mulscale20(ly,i)+inty;
            }

            /* Opposing projections on two walls leave no sliding direction. */
            templong1 = lx*(oxvect>>6) + ly*(oyvect>>6);
            for(i=cnt+1;i<=BOX_TRACES;i++)
            {
                j = hitwalls[i];
                templong2 = (clipx2[j]-clipx1[j])*(oxvect>>6);
                templong2 += (clipy2[j]-clipy1[j])*(oyvect>>6);
                if ((templong1^templong2) < 0)
                {
                    return(retval);
                }
            }

            keepaway(&goalx, &goaly, hitwall);
            xvect = ((goalx-intx)<<14);
            yvect = ((goaly-inty)<<14);

            if (cnt == BOX_TRACES) retval = clipobjectval[hitwall];
            hitwalls[cnt] = hitwall;
        }
        cnt--;

        *x = intx;
        *y = inty;
    } while (((xvect|yvect) != 0) && (hitwall >= 0) && (cnt > 0));

    for(j=0;j<clipsectnum;j++)
        if (inside(*x,*y,clipsectorlist[j]) == 1)
        {
            *sectnum = clipsectorlist[j];
            return(retval);
        }

    /* Outside the queue, prefer a containing sector, then the nearest height. */
    *sectnum = -1; templong1 = 0x7fffffff;
    for(j=numsectors-1;j>=0;j--)
        if (inside(*x,*y,j) == 1)
        {
            if (sector[j].ceilingstat&2)
                templong2 = (getceilzofslope((short)j,*x,*y)-(*z));
            else
                templong2 = (sector[j].ceilingz-(*z));

            if (templong2 > 0)
            {
                if (templong2 < templong1)
                    { *sectnum = j; templong1 = templong2; }
            }
            else
            {
                if (sector[j].floorstat&2)
                    templong2 = ((*z)-getflorzofslope((short)j,*x,*y));
                else
                    templong2 = ((*z)-sector[j].floorz);

                if (templong2 <= 0)
                {
                    *sectnum = j;
                    return(retval);
                }
                if (templong2 < templong1)
                    { *sectnum = j; templong1 = templong2; }
            }
        }

    return(retval);
}

/* The compiler shares the six-byte register restore and return with clipmove. */
void getcliplines(long x, long y, long z, long goalx, long goaly,
                  short sectnum, long walldist, long ceildist, long flordist,
                  char cliptype)
{
    walltype *wal, *wal2;
    spritetype *spr;
    sectortype *sec, *sec2;
    long i, j, k, l, clipsectcnt, startwall, endwall, cstat;
    long x1, y1, x2, y2, cx, cy, rad, xmin, ymin, xmax, ymax, daz, daz2;
    long bsz, dax, day, xoff, yoff, xspan, yspan, cosang, sinang, tilenum;
    long xrepeat, yrepeat, gx, gy, dx, dy;
    char clipyou;

    clipnum = 0;
    if (sectnum < 0) return;

    cx = ((x+goalx)>>1);
    cy = ((y+goaly)>>1);

    /* Pad the search for sprites on sector boundaries. */
    gx = goalx-x; gy = goaly-y;
    rad = nsqrtasm(gx*gx + gy*gy) + MAXCLIPDIST+walldist + 8;
    xmin = cx-rad; ymin = cy-rad;
    xmax = cx+rad; ymax = cy+rad;

    clipsectorlist[0] = sectnum;
    clipsectcnt = 0; clipsectnum = 1;
    while (clipsectcnt < clipsectnum)
    {
        sec = &sector[clipsectorlist[clipsectcnt]];
        startwall = sec->wallptr; endwall = startwall + sec->wallnum;
        for(j=startwall,wal=&wall[startwall];j<endwall;j++,wal++)
        {
            wal2 = &wall[wal->point2];
            x1 = wal->x; y1 = wal->y; x2 = wal2->x; y2 = wal2->y;
            if ((x1 < xmin) && (x2 < xmin)) continue;
            if ((x1 > xmax) && (x2 > xmax)) continue;
            if ((y1 < ymin) && (y2 < ymin)) continue;
            if ((y1 > ymax) && (y2 > ymax)) continue;

            dx = x2-x1; dy = y2-y1;
            if (dx*(y-y1) < (x-x1)*dy) continue;  /* Back face */

            if (dx > 0) dax = dx*(ymin-y1); else dax = dx*(ymax-y1);
            if (dy > 0) day = dy*(xmax-x1); else day = dy*(xmin-x1);
            if (dax >= day) continue;

            clipyou = 0;
            if (wal->nextsector < 0) clipyou = 1;
            if ((cliptype == 0) && (wal->cstat&1)) clipyou = 1;
            if ((cliptype == 1) && (wal->cstat&64)) clipyou = 1;
            /* The October code tests the floor even for a blocked wall.
             * The ceiling query only runs while the portal remains open. */
            sec2 = &sector[wal->nextsector];
            if (editstatus == 0)
            {
                if (rintersect(x,y,0,gx,gy,0,x1,y1,x2,y2,&dax,&day,&daz) == 0)
                    dax = x, day = y;
                daz = getflorzofslope(clipsectorlist[clipsectcnt],dax,day);
                daz2 = getflorzofslope(wal->nextsector,dax,day);

                if (daz2 < daz-(1<<8))
                    if ((sec2->floorstat&1) == 0)
                        if (z >= daz2-(flordist-1)) clipyou = 1;
                if (clipyou == 0)
                {
                    daz = getceilzofslope(clipsectorlist[clipsectcnt],dax,day);
                    daz2 = getceilzofslope(wal->nextsector,dax,day);
                    if (daz2 > daz+(1<<8))
                        if ((sec2->ceilingstat&1) == 0)
                            if (z <= daz2+(ceildist-1)) clipyou = 1;
                }
            }

            if (clipyou)
            {
                /* Expand both endpoints, then offset the wall itself. */
                bsz = walldist; if (gx < 0) bsz = -bsz;
                addclipline(x1-bsz,y1-bsz,x1-bsz,y1+bsz,(short)j+32768);
                addclipline(x2-bsz,y2-bsz,x2-bsz,y2+bsz,(short)j+32768);
                bsz = walldist; if (gy < 0) bsz = -bsz;
                addclipline(x1+bsz,y1-bsz,x1-bsz,y1-bsz,(short)j+32768);
                addclipline(x2+bsz,y2-bsz,x2-bsz,y2-bsz,(short)j+32768);

                dax = walldist; if (dy > 0) dax = -dax;
                day = walldist; if (dx < 0) day = -day;
                addclipline(x1+dax,y1+day,x2+dax,y2+day,(short)j+32768);
            }
            else
            {
                for(i=clipsectnum-1;i>=0;i--)
                    if (wal->nextsector == clipsectorlist[i]) break;
                if (i < 0) clipsectorlist[clipsectnum++] = wal->nextsector;
            }
        }

        clipsectcnt++;
    }

    /* Visit sprites only after all reachable sectors have been queued. */
    for(i=0;i<clipsectnum;i++)
    {
        for(j=headspritesect[clipsectorlist[i]];j>=0;j=nextspritesect[j])
        {
            spr = &sprite[j];
            cstat = spr->cstat;
            if (!(((cliptype == 0) && (cstat&1)) || ((cliptype == 1) && (cstat&256))))
                continue;
            x1 = spr->x; y1 = spr->y;
            switch(cstat&48)
            {
                case 0:  /* Camera-facing sprite */
                    if ((x1 >= xmin) && (x1 <= xmax) && (y1 >= ymin) && (y1 <= ymax))
                    {
                        k = ((tilesizy[spr->picnum]*spr->yrepeat)<<2);
                        if (cstat&128) daz = spr->z+(k>>1); else daz = spr->z;
                        if (picanm[spr->picnum]&0x00ff0000)
                            daz -= ((long)((signed char)((picanm[spr->picnum]>>16)&255))*spr->yrepeat<<2);
                        daz2 = daz-k;
                        daz += ceildist; daz2 -= flordist;
                        if ((z < daz) && (z > daz2))
                        {
                            bsz = (spr->clipdist<<2)+walldist; if (gx < 0) bsz = -bsz;
                            addclipline(x1-bsz,y1-bsz,x1-bsz,y1+bsz,(short)j+49152);
                            bsz = (spr->clipdist<<2)+walldist; if (gy < 0) bsz = -bsz;
                            addclipline(x1+bsz,y1-bsz,x1-bsz,y1-bsz,(short)j+49152);
                        }
                    }
                    break;
                case 16:  /* Wall sprite */
                    k = ((tilesizy[spr->picnum]*spr->yrepeat)<<2);
                    if (cstat&128) daz = spr->z+(k>>1); else daz = spr->z;
                    if (picanm[spr->picnum]&0x00ff0000)
                        daz -= ((long)((signed char)((picanm[spr->picnum]>>16)&255))*spr->yrepeat<<2);
                    daz2 = daz-k;
                    daz += ceildist; daz2 -= flordist;
                    if ((z < daz) && (z > daz2))
                    {
                        /* Rotate the two endpoints around the sprite center. */
                        tilenum = spr->picnum;
                        xoff = (long)((signed char)((picanm[tilenum]>>8)&255))+((long)spr->xoffset);
                        if ((cstat&4) > 0) xoff = -xoff;
                        k = spr->ang; l = spr->xrepeat;
                        dax = sintable[k&2047]*l; day = sintable[(k+1536)&2047]*l;
                        l = tilesizx[tilenum]; k = (l>>1)+xoff;
                        x1 -= mulscale16(dax,k); x2 = x1+mulscale16(dax,l);
                        y1 -= mulscale16(day,k); y2 = y1+mulscale16(day,l);
                        if (clipinsideboxline(cx,cy,x1,y1,x2,y2,rad) != 0)
                        {
                            dax = mulscale14(sintable[(spr->ang+256+512)&2047],walldist);
                            day = mulscale14(sintable[(spr->ang+256)&2047],walldist);

                            if ((x1-x)*(y2-y) >= (x2-x)*(y1-y))  /* Front face */
                            {
                                addclipline(x1+dax,y1+day,x2+day,y2-dax,(short)j+49152);
                            }
                            else
                            {
                                if ((cstat&64) != 0) continue;
                                addclipline(x2-dax,y2-day,x1-day,y1+dax,(short)j+49152);
                            }

                            /* Block movement past the nearer endpoint. */
                            if ((x2-x1)*(x-x1) + (y2-y1)*(y-y1) < 0)
                                { addclipline(x1-day,y1+dax,x1+dax,y1+day,(short)j+49152); }
                            else if ((x1-x2)*(x-x2) + (y1-y2)*(y-y2) < 0)
                                { addclipline(x2+day,y2-dax,x2-dax,y2-day,(short)j+49152); }
                        }
                    }
                    break;
                case 32:  /* Floor sprite */
                    daz = spr->z+ceildist;
                    daz2 = spr->z-flordist;
                    if ((z < daz) && (z > daz2))
                    {
                        if ((cstat&64) != 0)
                            if ((z > spr->z) == ((cstat&8)==0)) continue;

                        tilenum = spr->picnum;
                        xoff = (long)((signed char)((picanm[tilenum]>>8)&255))+((long)spr->xoffset);
                        yoff = (long)((signed char)((picanm[tilenum]>>16)&255))+((long)spr->yoffset);
                        if ((cstat&4) > 0) xoff = -xoff;
                        if ((cstat&8) > 0) yoff = -yoff;

                        k = spr->ang;
                        cosang = sintable[(k+512)&2047]; sinang = sintable[k];
                        xspan = tilesizx[tilenum]; xrepeat = spr->xrepeat;
                        yspan = tilesizy[tilenum]; yrepeat = spr->yrepeat;

                        dax = ((xspan>>1)+xoff)*xrepeat; day = ((yspan>>1)+yoff)*yrepeat;
                        rxi[0] = x1 + dmulscale16(sinang,dax,cosang,day);
                        ryi[0] = y1 + dmulscale16(sinang,day,-cosang,dax);
                        l = xspan*xrepeat;
                        rxi[1] = rxi[0] - mulscale16(sinang,l);
                        ryi[1] = ryi[0] + mulscale16(cosang,l);
                        l = yspan*yrepeat;
                        k = -mulscale16(cosang,l); rxi[2] = rxi[1]+k; rxi[3] = rxi[0]+k;
                        k = -mulscale16(sinang,l); ryi[2] = ryi[1]+k; ryi[3] = ryi[0]+k;

                        dax = mulscale14(sintable[(spr->ang-256+512)&2047],walldist);
                        day = mulscale14(sintable[(spr->ang-256)&2047],walldist);

                        if ((rxi[0]-x)*(ryi[1]-y) < (rxi[1]-x)*(ryi[0]-y))
                        {
                            if (clipinsideboxline(cx,cy,rxi[1],ryi[1],rxi[0],ryi[0],rad) != 0)
                                addclipline(rxi[1]-day,ryi[1]+dax,rxi[0]+dax,ryi[0]+day,(short)j+49152);
                        }
                        else if ((rxi[2]-x)*(ryi[3]-y) < (rxi[3]-x)*(ryi[2]-y))
                        {
                            if (clipinsideboxline(cx,cy,rxi[3],ryi[3],rxi[2],ryi[2],rad) != 0)
                                addclipline(rxi[3]+day,ryi[3]-dax,rxi[2]-dax,ryi[2]-day,(short)j+49152);
                        }

                        if ((rxi[1]-x)*(ryi[2]-y) < (rxi[2]-x)*(ryi[1]-y))
                        {
                            if (clipinsideboxline(cx,cy,rxi[2],ryi[2],rxi[1],ryi[1],rad) != 0)
                                addclipline(rxi[2]-dax,ryi[2]-day,rxi[1]-day,ryi[1]+dax,(short)j+49152);
                        }
                        else if ((rxi[3]-x)*(ryi[0]-y) < (rxi[0]-x)*(ryi[3]-y))
                        {
                            if (clipinsideboxline(cx,cy,rxi[0],ryi[0],rxi[3],ryi[3],rad) != 0)
                                addclipline(rxi[0]+dax,ryi[0]+day,rxi[3]+day,ryi[3]-dax,(short)j+49152);
                        }
                    }
                    break;
            }
        }
    }
}
