// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Move an overlapping point away from nearby walls. See docs/BUILD-SOURCE-REFERENCES.md. */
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

extern sectortype sector[];
extern walltype wall[];
extern short clipsectorlist[], clipsectnum, sintable[];
extern int clipinsidebox(long, long, short, long);
extern long getceilzofslope(short, long, long);
extern long getflorzofslope(short, long, long);
extern int getangle(long, long);
extern void updatesector(long, long, short *);

extern long divscale30(long, long);
#pragma aux divscale30 = "mov edx, eax" "sar edx,2" "shl eax,30" "idiv ebx" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long mulscale30(long, long);
#pragma aux mulscale30 = "imul ebx" "shrd eax, edx,30" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

/* This separate compilation jumps to the register restore in copytilepiece.
 * The caller receives the status in EAX. The jump consumes that value
 * and never returns to this function. */
extern void finish_wall_push(int);
#pragma aux finish_wall_push aborts parm [eax] modify exact [eax];
extern void release_push_frame(void);
#pragma aux release_push_frame = "add esp,40h" modify exact [];

void pushmove(long *x, long *y, long *z, short *sectnum,
             long walldist, long ceildist, long flordist, char cliptype)
{
    sectortype *sec, *sec2;
    walltype *wal;
    long i, j, k, t, dx, dy, dax, day, daz, daz2, bad, dir;
    short startwall, endwall, clipsectcnt;
    char bad2;
    long result;

    if (*sectnum < 0)
    {
        result = -1;
        goto done;
    }

    /* Up to 32 pushes, each taking at most 16 steps. */
    k = 32;
    dir = 1;
    do
    {
        bad = 0;

        clipsectorlist[0] = *sectnum;
        clipsectcnt = 0; clipsectnum = 1;
        do
        {
            sec = &sector[clipsectorlist[clipsectcnt]];
            if (dir > 0)
                startwall = sec->wallptr, endwall = startwall + sec->wallnum;
            else
                endwall = sec->wallptr, startwall = endwall + sec->wallnum;

            for (i = startwall, wal = &wall[startwall]; i != endwall; i += dir, wal += dir)
                if (clipinsidebox(*x, *y, i, walldist-4) == 1)
                {
                    j = 0;
                    if (wal->nextsector < 0) j = 1;
                    if ((cliptype == 0) && (wal->cstat&1)) j = 1;
                    if ((cliptype == 1) && (wal->cstat&64)) j = 1;
                    if (j == 0)
                    {
                        sec2 = &sector[wal->nextsector];

                        /* Project the position onto the portal segment. */
                        dax = wall[wal->point2].x-wal->x;
                        day = wall[wal->point2].y-wal->y;
                        daz = dax*((*x)-wal->x) + day*((*y)-wal->y);
                        if (daz <= 0)
                            t = 0;
                        else
                        {
                            daz2 = dax*dax+day*day;
                            if (daz >= daz2) t = (1<<30);
                            else t = divscale30(daz, daz2);
                        }
                        dax = wal->x + mulscale30(dax, t);
                        day = wal->y + mulscale30(day, t);

                        daz = getflorzofslope(clipsectorlist[clipsectcnt], dax, day);
                        daz2 = getflorzofslope(wal->nextsector, dax, day);
                        if ((daz2 < daz-(1<<8)) && ((sec2->floorstat&1) == 0))
                            if (*z >= daz2-(flordist-1)) j = 1;

                        daz = getceilzofslope(clipsectorlist[clipsectcnt], dax, day);
                        daz2 = getceilzofslope(wal->nextsector, dax, day);
                        if ((daz2 > daz+(1<<8)) && ((sec2->ceilingstat&1) == 0))
                            if (*z <= daz2+(ceildist-1)) j = 1;
                    }
                    if (j != 0)
                    {
                        j = getangle(wall[wal->point2].x-wal->x, wall[wal->point2].y-wal->y);
                        dx = (sintable[(j+1024)&2047]>>11);
                        dy = (sintable[(j+512)&2047]>>11);
                        bad2 = 16;
                        do
                        {
                            *x = (*x) + dx; *y = (*y) + dy;
                            bad2--; if (bad2 == 0) break;
                        } while (clipinsidebox(*x, *y, i, walldist-4) != 0);
                        bad = -1;
                        k--;
                        if (k <= 0)
                        {
                            result = bad;
                            goto done;
                        }
                        updatesector(*x, *y, sectnum);
                    }
                    else
                    {
                        for (j = clipsectnum-1; j >= 0; j--)
                            if (wal->nextsector == clipsectorlist[j]) break;
                        if (j < 0) clipsectorlist[clipsectnum++] = wal->nextsector;
                    }
                }

            clipsectcnt++;
        } while (clipsectcnt < clipsectnum);
        /* A second pass walks the same walls in reverse order. */
        dir = -dir;
    } while (bad != 0);

    result = bad;
done:
    release_push_frame();
    finish_wall_push(result);
}
